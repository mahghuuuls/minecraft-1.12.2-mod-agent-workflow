"""Immutable objects and project-owned profile revisions. No acquisition or launch."""
from contextlib import nullcontext
import hashlib
from pathlib import Path
import re
from grants import Sharing, allow
from local import read
from model import (canonical, digest, fields, fingerprint, identifier, identity,
                   relative, require, validate_input)
from preview import prior_files
from storage_io import (Approval, Integrity, checked, directory, match, publish,
                        publish_bytes, separate, transfer, verify, writer)


def policy_entries(policy):
    fields(policy,['schema','artifacts'],['provision','sharing','binding','prepare'])
    require(type(policy['schema']) is int and policy['schema']==1, "unsupported policy")
    entries = policy['artifacts']
    require(isinstance(entries,dict), "expected policy artifact map")
    approved = {}
    for key,art in entries.items():
        fields(art,['source','sha256','bytes','basis'],
               ['visibility','kind','classifier','version','upstream'])
        validate_input(dict(art,id=key,targets=['inputs/check']))
        approved[key] = identity(art)
    private = {a['sha256'] for a in approved.values() if a['visibility']=='private'}
    require(all(a['visibility']=='private' or a['sha256'] not in private for a in approved.values()),
            "conflicting visibility for shared bytes")
    return approved


def cache_usage(rows):
    """Count distinct content per origin. Only store receipts count as cache hits."""
    cache,local,granted = {},{},{}
    for hit,digest_value,size in rows:
        if hit:
            group = {'provision/local':local,'grant/payload':granted}.get(hit,cache)
            group[digest_value] = size
    return dict(hits=len(cache),reusedBytes=sum(cache.values()),localBytes=sum(local.values()),
                grantedBytes=sum(granted.values()))


def provenance(art):
    key = fingerprint({k:art.get(k) for k in ('source','version','classifier')})
    return dict(schema=1,resource=key,artifact=art)


class Store:
    def __init__(self, project, policy, roots, shared=None, protected=(),policy_file=None):
        self.entries = policy_entries(policy)
        self.policy_digest = fingerprint(policy)
        self.policy = policy
        self.provision = policy.get('provision')
        self.controls = policy.get('prepare')
        self.binding = None
        self.policy_file = policy_file
        checkout = directory(project)
        self.home = checkout/'workspace'/'dependency-manager'
        self.shared = directory(shared) if shared else None
        self.roots = {k:directory(p) for k,p in roots.items()}
        self.sharing = None
        self.purpose,self.pack = None,None
        if 'sharing' in policy:
            other = ([self.shared] if self.shared else [])+list(self.roots.values())
            self.sharing = Sharing(policy['sharing'],checkout,self.entries,other)
        destinations = [checkout] + ([self.shared] if self.shared else [])
        separate(destinations+list(self.roots.values()))
        self.protected = [directory(p) for p in protected]
        for path in self.protected:
            separate(destinations+[path])
        if 'binding' in policy:
            ref = policy['binding']
            fields(ref,['operationId','sha256'])
            require(re.fullmatch('[0-9a-f]{32}',identifier(ref['operationId'])), "invalid provisioning ID")
            self.binding_path = self.home/'work'/ref['operationId']/'provision.json'
            self.binding_hash = digest(ref['sha256'])
            require(checked(self.binding_path), "missing provision record")
            record,actual = read(self.binding_path,with_digest=True)
            if (not self.provision or actual!=self.binding_hash or record['schema']!=1 or
                    record['selection']!=self.provision['selection'] or record['javaSha256']!=self.provision['java']
                    or record['releaseSha256']!=self.provision['release']):
                raise Approval("provision record differs from approved binding")
            # An earlier copy of a granted build is never a local source.
            # Require the same producer, recipient, grant and checkout bindings.
            for key,row in record['inputs'].items():
                if row['origin']=='grant/payload':
                    allow(self.borrowed(key) and row.get('grant')==self.grant_digest(key))
            self.binding = record

    def check_policy(self):
        if self.binding and not match(self.binding_path,canonical(self.binding)):
            raise Integrity("provision record unavailable")
        if self.policy_file:
            current = read(self.policy_file)
            if fingerprint(current)!=self.policy_digest:
                raise Approval("policy changed, replan required")
        if self.sharing:
            for key in self.sharing.used:
                self.sharing.validate(key,self.entries[key],self.purpose,self.pack)

    def bind_purpose(self,selection):
        context = selection['purpose'],selection.get('pack')
        if self.purpose is not None:
            allow((self.purpose,self.pack)==context)
        self.purpose,self.pack = context

    def publication(self):
        return self.sharing.publication() if self.sharing else nullcontext()

    def borrowed(self,key):
        return self.sharing is not None and key in self.sharing.incoming

    def grant_digest(self,key):
        record = self.sharing.record(self.sharing.incoming[key],self.approved(key))
        return hashlib.sha256(record).hexdigest()

    def approved(self,key,item=None):
        art = self.entries.get(key)
        if art is None or (item is not None and identity(item)!=art):
            raise Approval(f"missing exact approval for {key}")
        return art

    def paths(self,art):
        shared = self.shared and art['visibility']=='public'
        root = (self.shared if shared else self.home/'private')/'v1'
        return self.object_paths(root,art)

    @staticmethod
    def object_paths(root,art):
        h = art['sha256']
        payload = root/'objects'/'sha256'/h[:2]/h/'payload'
        # One immutable source file may have multiple approved provenance records.
        receipt = root/'receipts'/fingerprint(art['source'])/h/(fingerprint(provenance(art))+'.json')
        return root,payload,receipt

    def source_path(self,key):
        art = self.approved(key)
        if not self.borrowed(key):
            if self.binding and key in self.binding['inputs'] and art['visibility']=='private':
                row = self.binding['inputs'][key]
                allow(row['identity']==art and row['origin']!='grant/payload')
                source = Path(self.binding['paths'][row['targets'][0]])
                verify(source,art)
                return source
            return self.paths(art)[1]
        self.check_policy()
        root = self.sharing.validate(key,art,self.purpose,self.pack)
        _,payload,receipt = self.object_paths(root,art)
        allow(match(receipt,canonical(provenance(art))))
        verify(payload,art)
        self.sharing.used.add(key)
        self.check_policy()
        return payload

    def lookup(self,item):
        key = item['id']
        art = self.approved(key,item)
        if self.borrowed(key):
            self.source_path(key)
            return 'grant/payload',art['bytes'],[]
        if self.binding and key in self.binding['inputs'] and art['visibility']=='private' and 'targets' in item:
            row = self.binding['inputs'][key]
            allow(row['identity']==art and row['targets']==item['targets'] and row['origin']!='grant/payload')
            for target in row['targets']:
                verify(Path(self.binding['paths'][target]),art)
            return 'provision/local',art['bytes'],[]
        _,payload,receipt = self.paths(art)
        if not match(receipt,canonical(provenance(art))):
            return None,art['bytes'],[]
        verify(payload,art)
        scope = 'shared' if self.shared and art['visibility']=='public' else 'private'
        return scope+'/'+art['sha256']+'/payload',art['bytes'],[]

    def ingest(self,key,location,metrics=None):
        art = self.approved(identifier(key))
        allow(not self.borrowed(key))
        alias,_,tail = relative(location).partition('/')
        require(alias in self.roots and tail, "select an approved source file")
        path = self.roots[alias]/tail
        require(checked(path), "missing source")
        def reopen():
            require(checked(path), "missing source")
            return path.open('rb')
        return self._commit(key,art,reopen,metrics,self.check_policy)

    def receive(self,key,stream,metrics,guard):
        art = self.approved(key)
        require(art['visibility']=='public', "private transfer refused")
        stream.seek(0)
        return self._commit(key,art,lambda:nullcontext(stream),metrics,guard)

    def _commit(self,key,art,open_source,metrics,guard):
        root,payload,receipt = self.paths(art)
        raw = canonical(provenance(art))
        h = art['sha256']
        with writer(root/'locks'/('source-'+fingerprint(art['source']))):
            with writer(root/'locks'/('object-'+h)):
                guard()
                by_source = directory(receipt.parent.parent, True)
                for row in by_source.iterdir():
                    if row.name != h and any(p.suffix=='.json' for p in directory(row).iterdir()):
                        raise Integrity("source identity already has different bytes")
                exists = match(receipt,raw)
                cached = checked(payload)
                with open_source() as stream:
                    if cached:
                        transfer(stream,art)
                        verify(payload,art)
                    elif exists:
                        raise Integrity("receipt without payload")
                    else:
                        publish(payload,stream,art,before_publish=guard,publication=self.publication)
                if metrics is not None:
                    metrics.update(hits=int(cached),reusedBytes=art['bytes'] if cached else 0,
                                   retainedBytes=0 if cached else art['bytes'])
                if not exists:
                    guard()
                    publish_bytes(receipt,raw,before_publish=guard,publication=self.publication)
                self.lookup(dict(art,id=key))
                guard()
        return dict(id=key,source=art['source'],sha256=h,receipt=fingerprint(provenance(art)),
                    cacheHit=cached,retainedBytes=0 if cached else art['bytes'],
                    reusedBytes=art['bytes'] if cached else 0)

    def profile(self,name):
        return self.home/'profiles'/relative(identifier(name))

    def revision(self,profile,revision):
        path = self.profile(profile)/'locks'/(digest(revision)+'.json')
        if not checked(path):
            raise Integrity("missing profile revision")
        lock,actual = read(path,with_digest=True)
        if actual!=revision or fingerprint(lock)!=revision:
            raise Integrity("invalid revision digest")
        prior_files(lock)
        require(lock['profile']==profile, "profile mismatch")
        return lock,actual

    def current(self,profile):
        pointer = self.profile(profile)/'current.json'
        if not checked(pointer):
            return None
        ref = read(pointer)
        fields(ref,['schema','revision'])
        require(type(ref['schema']) is int and ref['schema']==1, "invalid pointer")
        return self.revision(profile,ref['revision'])

    def activate(self,preview,approval,base):
        lock = preview['proposal']
        self.bind_purpose(lock)
        revision = fingerprint(lock)
        if not preview['complete'] or approval!=revision or base!=(preview['baseDigest'] or 'none'):
            raise Approval("review a complete proposal and supply its digest and base")
        files = prior_files(lock)
        for item in files.values():
            if not self.lookup(item)[0]:
                raise Integrity("missing verified receipt for "+item['id'])
        name = lock['profile']
        folder = self.profile(name)
        with writer(folder/'writer.lock'):
            self.check_policy()
            old = self.current(name)
            require(base==(old[1] if old else 'none'), "stale base, replan required")
            if old and (old[0]['purpose']=='pack' or lock['purpose']=='pack'):
                require(old[1]==revision, "locked pack cannot change")
            target = folder/'locks'/(revision+'.json')
            if not match(target,canonical(lock)):
                publish_bytes(target,canonical(lock),before_publish=self.check_policy,publication=self.publication)
            self.revision(name,revision)
            self.check_policy()
            if base!=revision:
                publish_bytes(folder/'current.json',canonical(dict(schema=1,revision=revision)),
                              replace=True,before_publish=self.check_policy,publication=self.publication)
        return revision
