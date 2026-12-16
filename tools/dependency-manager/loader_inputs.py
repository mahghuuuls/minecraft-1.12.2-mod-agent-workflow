"""Validate the Windows x64 input layout before any store publication."""
import hashlib
import re
from urllib.parse import urlsplit

from local import read
from model import array, relative, require
from storage_io import checked, verify

CLIENT = 'minecraft/client-1.12.2.jar'
SERVER = 'minecraft/server-1.12.2.jar'
ASSETS = 'assets/indexes/1.12.json'
GAME = 'inputs/net.minecraft.json'
LOADER = 'inputs/net.minecraftforge.json'
LWJGL = 'inputs/org.lwjgl3.json'
ARGUMENTS = 'inputs/server-original.args'
TWEAKER = 'net.minecraftforge.fml.common.launcher.FMLTweaker'
SERVER_TWEAKER = 'net.minecraftforge.fml.common.launcher.FMLServerTweaker'


def java_input(root,approval,major):
    require(root is not None, "bind the jdk root")
    java = root/'bin'/'java.exe'
    release = root/'release'
    if major==8 and not checked(java):
        java = root/'jre'/'bin'/'java.exe'
        if checked(root/'jre'/'release'):
            release = root/'jre'/'release'
    for key,path in [('java',java),('release',release)]:
        require(checked(path), "missing pinned JDK "+key)
        verify(path,dict(sha256=approval[key],bytes=path.stat().st_size))
    versions = re.findall(r'^JAVA_VERSION="([^"]+)"$',release.read_text(encoding='utf-8'),re.M)
    require(len(versions)==1, "expected a single Java version")
    version = versions[0].removeprefix('1.').split('.')[0]
    require(version==str(major), "Java major mismatch")
    return java


def windows(lib):
    rules = array(lib.get('rules',[]))
    allowed = not rules
    for rule in rules:
        os = rule.get('os',{})
        if os.get('name','windows')!='windows':
            continue
        require(set(os)<= {'name','arch'} and not rule.get('features'), "unsupported Windows rule")
        if 'arch' in os and not re.fullmatch(os['arch'],'amd64'):
            continue
        require(rule['action'] in ('allow','disallow'), "unsupported rule action")
        allowed = rule['action']=='allow'
    return allowed


def check_sha1(path,record):
    with path.open('rb') as source:
        value = hashlib.file_digest(source,'sha1').hexdigest()
    require(value==record['sha1'] and path.stat().st_size==record.get('size',path.stat().st_size),
            "metadata hash or size mismatch")


def check_assets(mc,paths):
    index = mc['assetIndex']
    require(index['id']=='1.12', "wrong asset index")
    check_sha1(paths[ASSETS],index)
    expected = {}
    for obj in read(paths[ASSETS])['objects'].values():
        h = obj['hash']
        require(re.fullmatch('[0-9a-f]{40}',h), "invalid asset hash")
        target = 'assets/objects/'+h[:2]+'/'+h
        require(expected.setdefault(target,obj['size'])==obj['size'], "conflicting asset sizes")
    require(expected and set(expected)=={p for p in paths if p.startswith('assets/objects/')},
            "asset inventory mismatch")
    for target,size in expected.items():
        check_sha1(paths[target],dict(sha1=target.split('/')[-1],size=size))


def classpath(metadata,roles,paths,*,skip=(),strict=False):
    cp,natives = [],[]
    def add(record,native=False,optional=False):
        path = record.get('path')
        if path:
            target = 'libraries/'+relative(path)
        else:
            name = relative(urlsplit(record['url']).path.split('/')[-1])
            matches = [t for t in paths if t.startswith('libraries/') and t.endswith('/'+name)]
            require(len(matches)==1, "expected one library named "+name)
            target = matches[0]
        if optional and target not in paths:
            return
        require(target in paths, "missing library "+target)
        require(roles[target] in (('native',) if native else ('library','loader')),
                "wrong library role for "+target)
        check_sha1(paths[target],record)
        if native:
            natives.append(target)
        if native or target not in cp:
            cp.append(target)

    for lib in array(metadata['libraries']):
        if not windows(lib) or ':'.join(lib['name'].split(':')[:2]) in skip:
            continue
        downloads = lib.get('downloads',{})
        classifier = lib.get('natives',{}).get('windows','natives-windows').replace(r'${arch}','64')
        native = downloads.get('classifiers',{}).get(classifier)
        require(native or 'windows' not in lib.get('natives',{}), "missing declared Windows native")
        if 'artifact' in downloads:
            add(downloads['artifact'],optional=bool(strict and native and 'natives' in lib))
        if native:
            add(native,native=True)
        require(native or 'artifact' in downloads or
                (not strict and not downloads and lib['name'].endswith(':999999.0-empty')),
                "unresolved library in metadata")
    return cp,natives


def cleanroom(spec,paths,roles,mc,loader):
    lwjgl = read(paths[LWJGL])
    require((mc['uid'],mc['version'])==('net.minecraft','1.12.2') and
            (lwjgl['uid'],lwjgl['version'])==('org.lwjgl',spec['lwjgl']) and
            (loader['uid'],loader['version'])==('net.minecraftforge',spec['version']),
            "wrong Cleanroom metadata")
    for meta in (mc,loader):
        require(spec['javaMajor'] in meta['compatibleJavaMajors'], "incompatible Java metadata")
    require(TWEAKER in loader['+tweakers'], "unknown Cleanroom tweaker")
    pins = [(r['uid'],r.get('equals')) for r in loader['requires']]
    require(sorted(pins)==[('net.minecraft','1.12.2'),('org.lwjgl',spec['lwjgl'])],
            "Cleanroom requirements differ")
    check_sha1(paths[CLIENT],mc['mainJar']['downloads']['artifact'])
    client,natives = [],[]
    for meta in (mc,loader,lwjgl):
        entries,platform = classpath(meta,roles,paths)
        client.extend(entries)
        natives.extend(platform)
    lines = paths[ARGUMENTS].read_text(encoding='utf-8').splitlines()
    require(len(lines)==5 and lines[0]=='-cp' and lines[2:]==[spec['main'],'--tweakClass',SERVER_TWEAKER],
            "unsupported five-line server arguments")
    server = [relative(v.replace('\\','/')) for v in lines[1].split(';')]
    require(all(roles.get(p) in ('loader','library') and p.startswith('libraries/') for p in server),
            "server classpath outside reviewed libraries")
    return client,server,natives


def forge(spec,paths,roles,mc,loader):
    require(mc['id']=='1.12.2' and loader['inheritsFrom']=='1.12.2' and
            loader['id'] in ('forge-'+spec['version'],'1.12.2-forge-'+spec['version'])
            and '--tweakClass '+TWEAKER in loader['minecraftArguments'],
            "wrong inherited Forge version or tweaker")
    check_sha1(paths[CLIENT],mc['downloads']['client'])
    check_sha1(paths[SERVER],mc['downloads']['server'])
    extras,platform = classpath(loader,roles,paths,strict=True)
    overrides = {':'.join(lib['name'].split(':')[:2]) for lib in loader['libraries']}
    vanilla,natives = classpath(mc,roles,paths,strict=True,skip=overrides)
    return extras+vanilla,extras+[SERVER],natives+platform


def validate(spec,paths,roles):
    mc,loader = read(paths[GAME]),read(paths[LOADER])
    require(loader['mainClass']==spec['main'], "wrong loader entry point")
    loader_rows = [row for row in loader['libraries'] if row['name']==spec['loaderLibrary']]
    require(len(loader_rows)==1, "missing or ambiguous loader coordinate")
    check_sha1(paths[spec['loaderTarget']],loader_rows[0]['downloads']['artifact'])
    resolve = cleanroom if 'serverArgs' in spec else forge
    client,server,natives = resolve(spec,paths,roles,mc,loader)
    require(natives and spec['loaderTarget'] in client and spec['loaderTarget'] in server,
            "native or matching client/server loader missing")
    declared = {p for p in paths if p.startswith('libraries/')}
    require(declared==(set(client)|set(server))-{SERVER}, "unexpected library outside classpaths")
    check_assets(mc,paths)
    return dict(client=client+[CLIENT],server=server,natives=natives)
