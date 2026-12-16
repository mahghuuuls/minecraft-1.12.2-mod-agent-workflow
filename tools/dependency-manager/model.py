"""Read-only request contracts and placement accounting."""
import hashlib
import json
import re


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def fields(obj, needed, optional=()):
    require(isinstance(obj, dict), "expected object")
    missing, extra = set(needed) - obj.keys(), obj.keys() - set(needed) - set(optional)
    require(not missing and not extra, f"missing fields {sorted(missing)}, unknown fields {sorted(extra)}")


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_+][A-Za-z0-9_+.-]{0,159}", value),
            "expected a logical identifier")
    return value


def array(value):
    require(isinstance(value, list), "expected array")
    return value


def relative(value):
    require(isinstance(value, str) and not re.search(r'[\\:*?"<>|\x00-\x1f]', value), "invalid path")
    for part in value.split('/'):
        require(part and not part.endswith((' ', '.')) and not re.match(
            r'(?i)^(con|aux|prn|nul|conin\$|conout\$|com[0-9¹²³]|lpt[0-9¹²³]) *(?:\.|$)', part),
            "unsafe path component")
    return value


def side(target):
    relative(target)
    root, _, tail = target.partition('/')
    require(tail and root in ('client', 'server', 'inputs', 'assets', 'libraries', 'minecraft'),
            "invalid target root")
    if root in ('client', 'server'):
        require(tail.startswith(('mods/', 'config/', 'scripts/')), "invalid game target")
        return root
    return 'shared'


def digest(value):
    require(isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value), "expected lowercase SHA-256")
    return value


def fingerprint(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def identity(item):
    art = {k:v for k,v in item.items() if k not in ('via','locations','targets','id')}
    art.setdefault('visibility','private')
    art.setdefault('classifier','primary')
    art.setdefault('kind','file')
    return art


def header(req):
    fields(req, ['schema', 'minecraft', 'purpose', 'loader', 'inputs'],
           ['pack','graph','recipe','profile','observed'])
    require(type(req['schema']) is int and req['schema'] == 1 and req['minecraft'] == '1.12.2',
            "expected schema 1 and Minecraft 1.12.2")
    require(req['loader'] in ('cleanroom', 'forge'), "unsupported loader")
    require(req['purpose'] in ('minimal-' + req['loader'], 'integration', 'pack'), "inconsistent purpose")
    if req['purpose'] == 'pack':
        identifier(req.get('pack'))
    else:
        require('pack' not in req, "unexpected pack")
    graph = req.get('graph', {})
    fields(graph, [], ['client','server'])
    identifier(req.get('profile','default'))
    require(array(req['inputs']) or graph or 'recipe' in req, "empty selection")


def validate_input(item):
    fields(item, ['id', 'source', 'sha256', 'targets'],
           ['locations', 'bytes', 'via', 'visibility', 'version', 'kind', 'classifier','basis','upstream'])
    for key in ('id', 'source', 'version', 'kind', 'classifier'):
        if key in item:
            identifier(item[key])
    digest(item['sha256'])
    if 'basis' in item:
        require(item['basis'] in ('manual','independent','publisher'), "unknown trust basis")
    if 'upstream' in item:
        checksum = item['upstream']
        fields(checksum,['algorithm','value'])
        algorithm = checksum['algorithm']
        require(algorithm in ('sha1','sha256','sha512'), "unsupported upstream digest")
        width = hashlib.new(algorithm).digest_size * 2
        require(isinstance(checksum['value'],str) and re.fullmatch('[0-9a-f]{%d}' % width,checksum['value']),
                "invalid upstream digest")
    require(item.get('basis') != 'publisher' or 'upstream' in item, "publisher checksum required")
    if 'bytes' in item:
        require(type(item['bytes']) is int and item['bytes'] >= 0, "invalid size")
    require(item.get('visibility', 'private') in ('public', 'private'), "invalid visibility")
    for parent in array(item.get('via', [])):
        identifier(parent)
    require(array(item['targets']), "missing targets")
    for target in item['targets']:
        side(target)
    for location in array(item.get('locations', [])):
        require('/' in relative(location), "expected alias/relative-path")
        identifier(location.split('/')[0])


def finding(code, chain, reason, action):
    return dict(code=code, chain=chain, reason=reason, action=action)


def placements(items):
    """Check every destination before probing sources, including file/directory collisions."""
    names, sizes, targets, problems = {}, {}, {}, []

    def collision(first, second, reason):
        for current, other in ((first, second), (second, first)):
            problems.append(finding(4, names[current], reason, f"resolve collision with {other}"))

    for item in items:
        validate_input(item)
        name = item['id']
        require(name not in names, f"duplicate id {name}")
        names[name] = item.get('via', []) + [name]
        if 'bytes' in item:
            require(sizes.setdefault(item['sha256'], item['bytes']) == item['bytes'],
                    "inconsistent sizes for one digest")
        for target in item['targets']:
            path = target.casefold()
            if path in targets:
                collision(targets[path], name, f"duplicate destination {target}")
            targets[path] = name
    for path, name in targets.items():
        prefix = path.rpartition('/')[0]
        while prefix:
            if prefix in targets:
                collision(targets[prefix], name, "file used as directory")
            prefix = prefix.rpartition('/')[0]
    return problems
