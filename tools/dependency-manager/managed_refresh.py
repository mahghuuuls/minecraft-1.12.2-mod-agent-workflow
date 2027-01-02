"""A stopped project build may change without changing the surrounding runtime."""
from copy import deepcopy
from pathlib import Path
import sys

from managed import installed
from inspection import read_info
from local import read
from model import canonical, fingerprint, identifier, require
from stage_checks import TOOLS, sides, check_children, inspect_folder, inspect_side, sha
from staging import named_file, pointer, publish_ready
from storage_io import publish_bytes, writer

sys.path.insert(0,str(TOOLS/'cleanroom-runtime'))
from common import RuntimeErrorDetail
from refresh import refresh


def replacement(gate):
    key = identifier(gate.control['projectJar'])
    store = gate.store
    require(key==store.controls.get('projectJar') and gate.lock['purpose']!='pack',
            "refresh requires the designated local project JAR")
    old,_ = store.revision(gate.lock['profile'],gate.receipt['revision'])
    require(key in old['artifacts'] and key in gate.files, "project build is missing")
    before = old['artifacts'][key]
    after = gate.lock['artifacts'][key]
    require(before['sha256']!=after['sha256'], "identical build, use verify")
    require(after['classifier']=='primary' and after['visibility']=='private'
            and not store.borrowed(key) and key not in store.binding['inputs'], "not a local runtime JAR")
    def stable(art):
        return {k:v for k,v in art.items() if k not in ('source','bytes','sha256','upstream')}
    require(stable(before)==stable(after), "changed build role or version requires fresh preparation")
    old['artifacts'][key] = after
    require(old==gate.lock, "other lock changes require fresh preparation")
    targets = [t for t in gate.files[key]['targets'] if t.split('/')[0] in sides(gate.profile)]
    names = {Path(t).name for t in targets}
    require(len(names)==1 and all(t.split('/')[1]=='mods' for t in targets), "ambiguous project placements")
    matches = [m for m in gate.profile['mods'] if Path(m['path']).name.casefold()==next(iter(names)).casefold()]
    require(len(matches)==1 and matches[0]['sha256']==before['sha256'], "project source mismatch")
    return key,targets,before['sha256'],after['sha256']


def replace_project(gate,work,metrics):
    store,root = gate.store,gate.root
    key,targets,old,new = replacement(gate)
    item = gate.files[key]
    candidate = named_file(store,store.source_path(key),targets[0],item,work,metrics)
    require(sha(candidate)==new, "candidate changed")
    rows = inspect_folder(candidate.parent)
    require(len(rows)==1 and rows[0]['classesScanned'] is True and rows[0]['sha256'].lower()==new,
            "ambiguous candidate inspection")
    prior_jar = root/targets[0]
    previous = [row for row in inspect_folder(prior_jar.parent) if row['file']==candidate.name]
    require(len(previous)==1 and previous[0]['classesScanned'] is True and previous[0]['sha256'].lower()==old,
            "previous project inspection unavailable")
    for target in targets:
        side = target.split('/')[0]
        require(read_info(rows[0],side)==read_info(previous[0],side),
                "changed mod identity or dependency closure requires fresh preparation")
    profile = deepcopy(gate.profile)
    manifest = deepcopy(gate.manifest)
    for mod in profile['mods']:
        if Path(mod['path']).name==candidate.name:
            mod.update(path=str(candidate),sha256=new)
    for entry in manifest['inputs']:
        if entry['path'] in targets:
            entry.update(source=str(candidate),sha256=new)
            manifest['immutable'][entry['path']] = new
    # No old receipt can be used after this transition, even if the process
    # dies before the runtime tool writes its own preparing marker.
    pending = canonical(dict(state='refreshing',operationId=work.name,previous=gate.reference))
    prior = gate.receipt
    gate.check()
    with writer(gate.profile_lock):
        publish_bytes(pointer(store),pending,replace=True,before_publish=gate.live,publication=store.publication)
    try:
        result = refresh(root,candidate,old,new)
    except RuntimeErrorDetail as exc:
        raise ValueError(str(exc)) from exc
    require(result['status']=='refreshed' and result['targets']==sorted(targets)
            and result['sha256']==new and result['previousSha256']==old, "runtime refresh result differs")
    metrics['stagedBytes'] = len(targets)*item['bytes']
    if 'profileSha256' in manifest:
        manifest['profileSha256'] = sha(root/'profile.json')
    require(read(root/'runtime.json')==manifest and read(root/'profile.json')==profile,
            "unexpected profile or manifest changes")
    hashes = dict(prior['files'])
    hashes.update({target:new for target in targets})
    for name in ('profile.json','runtime.json'):
        hashes[name] = sha(root/name)
    generated = manifest['allowedGenerated']
    installed(root,hashes,generated)
    check_children(root,gate.lock,sides(profile))
    deployed = {e['path']:e['sha256'] for e in manifest['inputs']}
    inspected = {side:inspect_side(root,side,gate.lock,deployed,store.controls) for side in sides(profile)}
    require(inspected==prior['inspection'], "dependency closure changed, prepare fresh")
    evidence = Path(result['evidence'])
    require(evidence.parent==root/'evidence' and sha(evidence/'previous.jar')==old
            and sha(evidence/'previous-runtime.json')==prior['manifestSha256']
            and sha(evidence/'previous-profile.json')==prior['files']['profile.json'], "missing previous pins")
    receipt = dict(prior,operationId=work.name,revision=gate.revision,policyDigest=store.policy_digest,
                   previous=gate.reference,refreshEvidence=evidence.name,files=hashes,
                   manifestSha256=hashes['runtime.json'],profileDigest=fingerprint(profile),
                   stagedBytes=metrics['stagedBytes'],viewBytes=metrics.get('viewBytes',0))
    def live():
        gate.current()
        require(pointer(store).read_bytes()==pending, "refresh authorization lost")
        require(not (root/'active.lock').exists() and not (root/'preparing.json').exists(),
                "runtime busy or refresh incomplete")
    gate.sources()
    installed(root,hashes,generated)
    with writer(gate.profile_lock):
        publish_bytes(work/'profile.json',canonical(profile),before_publish=live)
        publish_ready(store,work,receipt,live)
    return dict(revision=gate.revision,receiptDigest=fingerprint(receipt),manifestSha256=hashes['runtime.json'])
