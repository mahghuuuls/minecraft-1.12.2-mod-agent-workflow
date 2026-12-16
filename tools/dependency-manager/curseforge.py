"""Optional API-only lookup. Credentials never travel to file hosts."""
import os
import re
import time
from urllib.parse import parse_qsl, unquote, urlsplit

from model import array, fields, require
from storage_io import Approval, Integrity
from sources import Unavailable, address, filename, positive

API = 'https://api.curseforge.com/v1/mods/'
GAME = 432


def local_key():
    return os.environ.get('CURSEFORGE_API_KEY')


def coordinate(route):
    fields(route,['provider','project','file','filename'],['download','redirects'])
    project,file = positive(route['project']),positive(route['file'])
    filename(route['filename'])
    require(route['filename'].lower().endswith('.jar'), "expected a JAR")
    return project,file


def fallback(route,art):
    project,file = coordinate(route)
    return dict(provider='curseforge',project=project,file=file,filename=route['filename'],
                bytes=art['bytes'],sha256=art['sha256'])


def check_link(url,name):
    address(url)
    parts = urlsplit(url)
    if (not parts.hostname.endswith('.forgecdn.net') or
            unquote(parts.path.rsplit('/',1)[-1])!=name):
        raise Approval("unapproved file host or filename")
    for key,value in parse_qsl(parts.query,max_num_fields=64):
        if key.lower()=='expires' and (not value.isdecimal() or int(value)<=time.time()):
            raise Unavailable("denied or expired file")


def resolve(client,route,art):
    project,file = coordinate(route)
    approved = route.get('download')
    if not approved or address(approved)!=approved:
        raise Approval("exact query-free CDN path required")
    check_link(approved,route['filename'])
    for target in route.get('redirects',[]):
        check_link(target,route['filename'])
    checksum = art.get('upstream',{})
    if checksum.get('algorithm')!='sha1':
        raise Approval("review publisher SHA-1 or use manual import")
    if client.secret is None:
        raise Unavailable("CurseForge disabled")
    client.guard()
    token = client.secret()
    if not isinstance(token,str) or not re.fullmatch(r'[!-~]{1,512}',token):
        raise Unavailable("missing CurseForge key")
    headers = {'x-api-key':token}
    base = API+str(project)
    mod = client.metadata(base,headers).get('data')
    require(isinstance(mod,dict) and positive(mod.get('id'))==project and mod.get('gameId')==GAME,
            "unexpected project")
    if mod.get('allowModDistribution') is not True or mod.get('isAvailable') is not True:
        raise Unavailable("publisher distribution unavailable")
    path = base+'/files/'+str(file)
    record = client.metadata(path,headers).get('data')
    require(isinstance(record,dict) and positive(record.get('id'))==file
            and positive(record.get('modId'))==project and record.get('gameId')==GAME
            and record.get('fileName')==route['filename']
            and '1.12.2' in array(record.get('gameVersions')), "unexpected CurseForge file")
    if record.get('isAvailable') is not True:
        raise Unavailable("publisher distribution unavailable")
    hashes = [h.get('value') for h in array(record.get('hashes'))
              if isinstance(h,dict) and type(h.get('algo')) is int and h['algo']==1]
    if (record.get('fileLength')!=art['bytes'] or len(hashes)!=1 or
            not isinstance(hashes[0],str) or hashes[0].lower()!=checksum['value']):
        raise Integrity("publisher file does not match pin")
    link = client.metadata(path+'/download-url',headers).get('data')
    if not link:
        raise Unavailable("denied or expired file")
    check_link(link,route['filename'])
    if address(link)!=approved:
        raise Approval("download URL differs from approved file")
    return link
