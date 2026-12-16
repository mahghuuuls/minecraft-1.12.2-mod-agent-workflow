"""Exact HTTPS sources. Provider responses never grant additional permissions."""
from contextlib import contextmanager
import http.client
import json
import re
import time
from urllib.parse import quote, urlsplit

from model import Invalid, array, fields, fingerprint, identifier, relative, require
from storage_io import Approval, Integrity, transfer


MAX_FILE = 512 * 1024 * 1024
MAX_METADATA = 2 * 1024 * 1024


def public_source(route):
    """An immutable file identity is independent of aliases and redirect policy."""
    require(isinstance(route,dict), "invalid source descriptor")
    provider = identifier(route.get('provider'))
    coordinates = {k:v for k,v in route.items() if k!='redirects'}
    if provider=='github':
        for field in ('owner','repository'):
            coordinates[field] = identifier(route.get(field)).lower()
    if provider=='curseforge':
        coordinates = dict(provider=provider,project=positive(route.get('project')),
                           file=positive(route.get('file')))
    return provider+'.'+fingerprint(coordinates)


class Unavailable(Invalid):
    pass


class HTTPS:
    @contextmanager
    def get(self,url,headers):
        parts = urlsplit(url)
        conn = http.client.HTTPSConnection(parts.hostname,timeout=15)
        try:
            conn.request('GET',parts.path+('?' + parts.query if parts.query else ''),headers=headers)
            with conn.getresponse() as response:
                yield response
        finally:
            conn.close()


def address(url):
    require(isinstance(url,str) and len(url)<=8192 and url.isascii() and
            re.fullmatch(r'https://[a-z0-9.-]+/[^\s\\#]+',url), "invalid HTTPS address")
    parts = urlsplit(url)
    require(not re.search(r'[\x00-\x20\x7f]',url) and
            not re.search(r'%(?!20|2[Bb])',parts.path) and
            all(s not in ('','.','..') for s in parts.path[1:].split('/')), "unsafe source path")
    return url.partition('?')[0]


def positive(value):
    require(type(value) is int and 0<value<2**63, "invalid provider id")
    return value


def filename(value):
    require('/' not in relative(value) and value.isascii(), "invalid filename")
    return quote(value,safe='+')


def reject_duplicates(pairs):
    require(len(pairs)==len(dict(pairs)), "duplicate metadata field")
    return dict(pairs)


class Limited:
    def __init__(self,response,limit,client):
        self.response,self.remaining,self.client = response,limit,client

    def read(self,size):
        self.client.check()
        chunk = self.response.read1(min(size,65536,self.remaining+1))
        self.client.metrics['transferredBytes'] += len(chunk)
        self.remaining -= len(chunk)
        if self.remaining<0:
            raise Integrity("response exceeded size limit")
        return chunk


class Client:
    def __init__(self,transport,guard,metrics,secret=None):
        self.transport,self.guard,self.metrics = transport,guard,metrics
        self.secret = secret
        self.deadline = time.monotonic()+120

    def check(self):
        if time.monotonic()>self.deadline:
            raise Unavailable("transfer deadline exceeded")

    @contextmanager
    def open(self,url,limit,*,headers=None,redirects=(),exact=False,check_redirect=None):
        seen = set()
        for _ in range(4):
            self.check()
            clean = address(url)
            require(clean not in seen, "redirect loop")
            seen.add(clean)
            self.guard()
            request = {'User-Agent':'Minecraft1122DependencyManager/1.0','Accept-Encoding':'identity'}
            if headers:
                request.update(headers)
            self.metrics['calls'] += 1
            with self.transport.get(url,request) as response:
                if response.status in (301,302,303,307,308):
                    target = response.getheader('Location')
                    try:
                        allowed = redirects and address(target) in redirects
                    except Invalid:
                        allowed = False
                    if not allowed:
                        raise Approval("redirect outside approved file scope")
                    if check_redirect:
                        check_redirect(target)
                    url,headers = target,None
                    continue
                if response.status==429:
                    raise Unavailable("rate limited")
                if response.status in (401,403,404,410):
                    raise Unavailable("denied or expired file")
                if response.status!=200:
                    raise Unavailable("unexpected provider status")
                if response.getheader('Content-Encoding') not in (None,'identity'):
                    raise Unavailable("unsupported content encoding")
                length = response.getheader('Content-Length')
                if length is not None:
                    if not re.fullmatch('[0-9]{1,12}',length) or int(length)>limit or (
                            exact and int(length)!=limit):
                        raise Integrity("unexpected content length")
                stream = Limited(response,limit,self)
                yield stream
                if length is not None and limit-stream.remaining!=int(length):
                    raise Integrity("incomplete response")
                return
        raise Approval("redirect limit exceeded")

    def metadata(self,url,headers=None):
        chunks = []
        with self.open(url,MAX_METADATA,headers=headers) as stream:
            while chunk := stream.read(65536):
                chunks.append(chunk)
        data = json.loads(b''.join(chunks).decode('utf-8'),object_pairs_hook=reject_duplicates)
        require(isinstance(data,dict), "invalid metadata")
        return data


def modrinth(client,route,art):
    fields(route,['provider','project','version','filename'],['redirects'])
    version,project = identifier(route['version']),identifier(route['project'])
    name = filename(route['filename'])
    require(art['classifier']=='primary' and not re.search(
        r'(?i)[.-](dev|sources|javadoc)\.jar$',name), "non-runtime file")
    data = client.metadata('https://api.modrinth.com/v2/version/'+version)
    require(data.get('id')==version and data.get('project_id')==project
            and '1.12.2' in array(data.get('game_versions')), "unexpected Modrinth identity")
    files = array(data.get('files'))
    require(all(isinstance(f,dict) for f in files), "unsupported file records")
    primary = [f for f in files if f.get('primary') is True]
    require(len(primary)==1 and primary[0].get('filename')==route['filename'], "ambiguous primary file")
    record = primary[0]
    checksum = art.get('upstream',{})
    hashes = record.get('hashes')
    if (record.get('size')!=art['bytes'] or not isinstance(hashes,dict)
            or checksum.get('algorithm')!='sha512' or hashes.get('sha512')!=checksum['value']):
        raise Integrity("unverified Modrinth checksum or size")
    url = record.get('url')
    prefix = 'https://cdn.modrinth.com/data/'+project+'/versions/'+version+'/'
    require(address(url) in (prefix+name,prefix+name.replace('+','%2B')), "unexpected CDN file")
    return url


def origin(client,route,art):
    provider = route['provider']
    if provider=='curseforge':
        from curseforge import resolve
        return resolve(client,route,art),{}
    if provider=='github':
        fields(route,['provider','owner','repository','asset'],['redirects'])
        repo = identifier(route['owner'])+'/'+identifier(route['repository'])
        return ('https://api.github.com/repos/'+repo+'/releases/assets/'+str(positive(route['asset'])),
                {'Accept':'application/octet-stream'})
    if provider=='modrinth':
        return modrinth(client,route,art),{}
    if provider=='maven':
        fields(route,['provider','group','module','version','filename'],['redirects'])
        group = '/'.join(identifier(p) for p in route['group'].split('.'))
        module,version = identifier(route['module']),identifier(route['version'])
        name = filename(route['filename'])
        prefix = module+'-'+version
        require(not version.upper().endswith('SNAPSHOT') and
                (name==prefix+'.jar' or name.startswith(prefix+'-') and name.endswith('.jar')),
                "unexpected Maven coordinate")
        return 'https://repo.maven.apache.org/maven2/'+group+'/'+module+'/'+version+'/'+name,{}
    if provider=='minecraft':
        fields(route,['provider','host','path'],['redirects'])
        require(route['host'] in ('libraries.minecraft.net','resources.download.minecraft.net',
                                  'piston-data.mojang.com','piston-meta.mojang.com',
                                  'launchermeta.mojang.com','launcher.mojang.com'), "unknown Minecraft host")
        return 'https://'+route['host']+'/'+quote(relative(route['path']),safe='/+'),{}
    raise Approval("unsupported provider")


def download(client,route,art,out):
    require(isinstance(route,dict) and isinstance(route.get('provider'),str), "missing adapter")
    require(0<art['bytes']<=MAX_FILE, "unsupported file size")
    redirects = array(route.get('redirects',[]))
    require(all(address(url)==url for url in redirects), "approve exact paths without queries")
    url,headers = origin(client,route,art)
    check_redirect = None
    if route['provider']=='curseforge':
        from curseforge import check_link
        def check_redirect(target):
            check_link(target,route['filename'])
    with client.open(url,art['bytes'],headers=headers,redirects=redirects,exact=True,
                     check_redirect=check_redirect) as stream:
        transfer(stream,art,out)
    client.check()
