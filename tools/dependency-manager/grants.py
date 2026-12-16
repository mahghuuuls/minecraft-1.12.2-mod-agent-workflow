"""Cooperative project bindings and producer-owned, exact build permissions."""
from contextlib import contextmanager, ExitStack
from pathlib import Path
import time

from model import (Invalid, array, canonical, digest, fields, fingerprint, identifier,
                   require)
from storage_io import Approval, checked, directory, match, publish_bytes, separate, writer


def allow(condition):
    if not condition:
        raise Approval("private build permission unavailable")


def binding(path):
    """Bind both the canonical path and the directory instance on this machine."""
    folder = directory(path)
    info = folder.stat()
    return fingerprint([str(folder),info.st_dev,info.st_ino])


def location(checkout,grant_id):
    return checkout/'workspace'/'dependency-manager'/'grants'/fingerprint(grant_id)


class Sharing:
    def __init__(self,settings,checkout,entries,other_roots):
        fields(settings,['project','checkouts','grants'],['revocations'])
        self.project = identifier(settings['project'])
        self.paths = {}
        paths = settings['checkouts']
        require(isinstance(paths,dict), "expected checkout bindings")
        for name,raw in paths.items():
            require(isinstance(raw,str), "invalid checkout path")
            path = Path(raw)
            # Other projects must not be probed during policy parsing.
            require(path.is_absolute() and path.parent!=path and len(path.drive)==2
                    and '..' not in path.parts, "expected absolute local checkout")
            self.paths[identifier(name)] = path
        require(len(set(k.lower() for k in paths))==len(paths), "ambiguous project identity")
        allow(str(self.paths.get(self.project))==str(checkout))
        separate(list(self.paths.values())+other_roots)
        self.checkout = checkout
        self.bound = binding(checkout)
        self.revocations = {identifier(v) for v in array(settings.get('revocations',[]))}
        self.records = {}
        self.incoming = {}
        self.used = set()
        rules = settings['grants']
        require(isinstance(rules,dict), "expected named permissions")
        for name,rule in rules.items():
            identifier(name)
            fields(rule,['producer','consumer','artifact','sha256','purpose'],['expires','pack'])
            sender,recipient = identifier(rule['producer']),identifier(rule['consumer'])
            allow(sender!=recipient and self.project in (sender,recipient)
                  and sender in paths and recipient in paths)
            key = identifier(rule['artifact'])
            art = entries.get(key)
            allow(art and art['visibility']=='private' and art['sha256']==digest(rule['sha256']))
            require(rule['purpose'] in ('integration','minimal-forge','minimal-cleanroom','pack'),
                    "invalid permission purpose")
            if rule['purpose']=='pack':
                identifier(rule.get('pack'))
            else:
                require('pack' not in rule, "unexpected pack permission")
            if 'expires' in rule:
                require(type(rule['expires']) is int and rule['expires']>0, "invalid expiry")
            self.records[name] = dict(rule)
            if recipient==self.project:
                allow(key not in self.incoming)
                self.incoming[key] = name
        restricted = {entries[k]['sha256'] for k in self.incoming}
        allow(all(k in self.incoming or a['sha256'] not in restricted for k,a in entries.items()))

    def deadline(self,name):
        rule = self.records[name]
        allow('expires' not in rule or time.time()<rule['expires'])

    @contextmanager
    def publication(self):
        # Same byte locks as revocation, in a stable order across consumers.
        names = [self.incoming[key] for key in self.used]
        folders = [location(self.paths[self.records[n]['producer']],n) for n in names]
        with ExitStack() as stack:
            for folder in sorted(folders):
                stack.enter_context(writer(folder/'writer.lock',existing=True))
            yield

    def record(self,name,art):
        rule = self.records[name]
        return canonical(dict(schema=1,id=name,producer=rule['producer'],consumer=rule['consumer'],
                              fromBinding=binding(self.paths[rule['producer']]),
                              toBinding=binding(self.paths[rule['consumer']]),
                              purpose=rule['purpose'],pack=rule.get('pack'),expires=rule.get('expires'),
                              sha256=rule['sha256'],identity=fingerprint(art)))

    def validate(self,key,art,purpose,pack):
        """Only consult one known producer record. Never scan its files."""
        name = self.incoming[key]
        rule = self.records[name]
        allow(rule['purpose']==purpose and rule.get('pack')==pack and art['sha256']==rule['sha256'])
        self.deadline(name)
        producer = self.paths[rule['producer']]
        folder = location(producer,name)
        try:
            allow(binding(self.checkout)==self.bound)
            expected = self.record(name,art)
            allow(not checked(folder/'revoked.json') and match(folder/'grant.json',expected))
        except (Invalid,OSError) as exc:
            raise Approval("private build permission unavailable") from exc
        self.deadline(name)
        return producer/'workspace'/'dependency-manager'/'private'/'v1'

    def change(self,store,name,*,revoke):
        """Issue once or retire an ID permanently. Both operations need explicit controller intent."""
        identifier(name)
        if revoke:
            allow(name in self.revocations)
        else:
            allow(name in self.records and name not in self.revocations)
            rule = self.records[name]
            allow(rule['producer']==self.project and rule['artifact'] not in self.incoming)
            self.deadline(name)
            key = rule['artifact']
            art = store.approved(key)
            allow(store.lookup(dict(id=key,**art))[0])
            raw = self.record(name,art)
        folder = location(self.checkout,name)
        def guard():
            store.check_policy()
            allow(binding(self.checkout)==self.bound)
            if not revoke:
                self.deadline(name)
                allow(self.record(name,art)==raw and not checked(folder/'revoked.json'))
        with writer(folder/'writer.lock'):
            guard()
            if revoke:
                allow(checked(folder/'grant.json'))
                path = folder/'revoked.json'
                raw = canonical(dict(schema=1,revoked=True,id=name))
            else:
                path = folder/'grant.json'
            if checked(path):
                allow(path.read_bytes()==raw)
            else:
                publish_bytes(path,raw,before_publish=guard)
            guard()
        return dict(findings=[],permission='revoked' if revoke else 'issued')
