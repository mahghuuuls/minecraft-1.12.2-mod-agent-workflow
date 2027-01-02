"""Use the existing supervisor for process ownership, steps, evidence and shutdown."""
from contextlib import redirect_stdout
import os
import re
import sys
import time

from local import read
from managed import operation_id
from model import canonical, digest, fields, finding, fingerprint, identifier, require
from stage_checks import TOOLS, sha, tree
from storage_io import match, publish_bytes, writer

sys.path.insert(0,str(TOOLS/'cleanroom-runtime'))
from common import RuntimeErrorDetail
from session import Session
from windows_job import Job

# In-process test seam only. Controller files can never provide an executable.
JOB_TYPE = Job


class GuardedJob:
    def __init__(self,gate,session):
        self.gate = gate
        self.session = session
        self.owner = gate.root/'active.lock'
        lock = read(self.owner)
        require(lock.get('pid')==os.getpid() and lock.get('evidence')==str(session.evidence),
                "unexpected supervisor ownership")
        self.token = lock
        self.job = JOB_TYPE()

    def start(self,command,**options):
        gate = self.gate
        server = self.session.games.get('server')
        live = (options['cwd']==gate.root/'client' and server is not None
                and server.p is not None and server.p.poll() is None)
        gate.check(owned=True,live_server=live)
        # Serialize the last authority check and process creation, never the
        # wait for readiness or shutdown. No artifact cache writer is held.
        with writer(gate.profile_lock),gate.store.publication():
            gate.live()
            require(read(self.owner)==self.token, "supervisor ownership changed")
            require(time.monotonic()<self.session.deadline, "session deadline expired before process creation")
            return self.job.start(command,**options)

    def close(self):
        self.job.close()


def validate(control):
    plan = control['plan']
    steps = plan['steps']
    require(any(step['action']=='start' for step in steps), "no launch requested")
    for step in steps:
        require('configFixture' not in step and 'resourcePack' not in step,
                "use a separate preparation for changed inputs")
    criteria = control['criteria']
    require(isinstance(criteria,dict), "expected named assertions")
    indexes = set()
    for name,spec in criteria.items():
        identifier(name)
        require(isinstance(spec,dict), "expected criterion object")
        if 'refusal' in spec:
            fields(spec,['step','refusal'])
            fields(spec['refusal'],['command','detail'])
            require(all(isinstance(value,str) and value.strip() and '\n' not in value and '\r' not in value
                        for value in spec['refusal'].values()), "expected exact refusal command and detail")
        else:
            fields(spec,['step','assertion','predicate','expected'],['attribute','targetUuid','player'])
            require(type(spec['assertion']) is int and spec['assertion']>=0 and
                    all(isinstance(v,str) and v for k,v in spec.items() if k not in ('step','assertion')),
                    "expected assertion index and exact result fields")
        index = spec['step']
        require(type(index) is int and 0<=index<len(steps), "invalid criterion step")
        step = steps[index]
        require(step['action']=='request' and step.get('channel','inbox')=='inbox'
                and re.fullmatch(r'run [A-Za-z0-9_-]+',step['text']),
                "criterion needs a named world bundle")
        if 'refusal' in spec:
            require(step.get('expect')=='failed' and step.get('reason')=='bundleFailed',
                    "refusal needs an expected bundleFailed result")
        else:
            require(step.get('expect','done')=='done', "assertion needs a successful bundle")
        require(index not in indexes, "use separate evidence for each criterion")
        indexes.add(index)


def paired_handshake(folder,events,session):
    """Use a dedicated server log only for a single unambiguous local join."""
    launches = [e for e in events if e['event']=='launched']
    bindings = [e for e in events if e['event']=='server-configured']
    joins = [e for e in events if e['event']=='request' and e['side']=='client'
             and e['text'].startswith(('connect ','open ','create '))]
    if (not session or [e['side'] for e in launches]!=['server','client']
            or len(bindings)!=1 or bindings[0]['bind']!='127.0.0.1'
            or sum(e['event']=='local-pairing' for e in events)!=1 or len(joins)!=1):
        return None
    port = bindings[0]['port']
    if joins[0]['text']!=f'connect 127.0.0.1:{port}' or joins[0]['answer']['outcome']!='done':
        return None
    server,client = [folder/identifier(e['label'])/'console.log' for e in launches]
    if not server.is_file() or not client.is_file():
        return None
    with client.open(encoding='utf-8',errors='replace') as stream:
        connections = [line.rstrip() for line in stream if 'Connecting to ' in line]
    if len(connections)!=1 or not connections[0].endswith(f'Connecting to 127.0.0.1, {port}'):
        return None
    with server.open(encoding='utf-8',errors='replace') as stream:
        proof = [line for line in stream if 'Client attempting to join with ' in line
                 or ' logged in with entity id ' in line or '[CLIENT_HELLO]' in line]
    if (len(proof)==3 and '[FML]: Client attempting to join with ' in proof[0]
            and f' {session.player}[/127.0.0.1:' in proof[1]
            and '[DevToolkit][CLIENT_HELLO] side=SERVER ' in proof[2]
            and f' player={session.player} playerUuid={session.player_uuid} connection=1 ' in proof[2]):
        return server
    return None


def discovery(folder,receipt,events,session=None):
    """Report only unambiguous Forge handshake observations, separately from join success."""
    if 'client' not in receipt['inspection']:
        require(not any(e['event']=='launched' and e['side']=='client' for e in events),
                'client absent from prepared inspection')
        return {},'unknown'
    expected = dict(receipt['inspection']['client']['provided'])
    for row in receipt['inspection']['client']['mods'].values():
        expected.update(row['provides'])
    versions = {}
    incomplete = False
    paired = any(e['event']=='request' and e['side']=='client' and e['text'].startswith('connect ')
                 for e in events)
    remote_log = paired_handshake(folder,events,session) if paired else None
    for launch in events:
        if launch['event']!='launched' or launch['side']!='client':
            continue
        label = identifier(launch['label'])
        records = versions[label] = []
        log = remote_log if paired else folder/label/'console.log'
        if not log or not log.is_file():
            incomplete = True
            continue
        with log.open(encoding='utf-8',errors='replace') as stream:
            for line in stream:
                marker = re.search(r'Client attempting to join with (\d+) mods\s*:\s*(.+)',line)
                if not marker:
                    incomplete |= 'Client attempting to join with ' in line
                    continue
                items = [v.strip().split('@',1) for v in marker[2].split(',')]
                if len(items)!=int(marker[1]) or not all(len(v)==2 for v in items):
                    incomplete = True
                    continue
                found = {key.lower():value for key,value in items}
                if len(found)==len(items) and all(found.values()):
                    records.append(found)
                else:
                    incomplete = True
        incomplete |= not records
    mismatch = any(k not in row or (v is not None and row[k]!=v)
                   for records in versions.values() for row in records for k,v in expected.items())
    status = 'unknown' if incomplete or not versions else 'matched'
    return versions,'mismatch' if mismatch else status


def zero(value):
    return type(value) in (int,str) and value in (0,'0')


def assertion(data,spec):
    rows = data.get('assertions')
    index = spec['assertion']
    if (not isinstance(rows,list) or index>=len(rows) or not zero(data.get('tolerated'))
            or str(data.get('stoppedEarly')).lower()!='false' or data.get('failures')!=[]):
        return 'unresolved'
    row = rows[index]
    if not isinstance(row,dict) or not all(row.get(k)==v for k,v in spec.items() if k not in ('step','assertion')):
        return 'unresolved'
    if row.get('outcome')=='pass' and row.get('observed') is not None:
        return 'passed'
    return 'failed' if row.get('outcome')=='fail' else 'unresolved'


def refusal_matches(request,event,step,expected):
    """The Toolkit reports command failures as text. Only accept a dedicated one-command bundle."""
    if (not request or event['event']!='bundle-result' or request['text']!=step['text']
            or request['side']!=step['side'] or event['side']!=step['side']):
        return False
    answer = request['answer']
    data = event['result']
    bundle = step['text'][4:]
    failures = data.get('failures')
    if not isinstance(failures,list) or len(failures)!=1 or not isinstance(failures[0],dict):
        return False
    failure = failures[0]
    identity = answer.get('hash')
    if (not isinstance(identity,str) or not re.fullmatch('[0-9a-f]{64}',identity)
            or not all(row.get('hash')==identity and row.get('bundle')==bundle for row in (data,failure,answer))):
        return False
    for row in (answer,data):
        if (any(type(row.get(k)) not in (int,str) or str(row[k])!='1' for k in ('executed','failed','total'))
                or any(not zero(row.get(k)) for k in ('tolerated','toleratedBuiltIn','toleratedDeclared'))
                or str(row.get('stoppedEarly')).lower()!='true'):
            return False
    return (answer.get('outcome')=='failed' and answer.get('reason')=='bundleFailed'
            and answer.get('request')==step['text'] and answer.get('verb')=='run'
            and isinstance(answer.get('id'),str) and bool(answer['id']) and answer['id']==data.get('requestId')
            and data.get('channel')=='inbox' and data.get('assertions')==[] and data.get('toleratedSteps')==[]
            and failure.get('side')=='SERVER' and failure.get('message')=='Bundle command failed'
            and zero(failure.get('index')) and failure.get('command')==expected['command']
            and failure.get('detail')==answer.get('firstFailure')==expected['detail'])


def outcome(events,control,result,simulated,discovered):
    criteria = {v['step']:k for k,v in control['criteria'].items()}
    checks = {name:'unresolved' for name in criteria.values()}
    pending = None
    index = None
    launched,ready,stopped = set(),set(),set()
    active = {}
    interrupted = False
    joined = in_world = failed = False
    for event in events:
        kind = event['event']
        if kind=='step':
            index = event['index']
            pending = None
        elif kind=='launched':
            launched.add(event['label'])
            active[event['side']] = event['label']
            if event['side']=='client':
                in_world = False
        elif kind=='ready' and active.get(event['side'])==event['label']:
            ready.add(event['label'])
        elif kind in ('stopped','expected-exit','intentional-interruption','forced-cleanup'):
            label = active.pop(event['side'],None)
            interrupted |= kind=='intentional-interruption'
            if kind in ('stopped','expected-exit') and event['exitCode']==0 and label==event.get('label',label):
                stopped.add(label)
            if event['side']=='client':
                in_world = False
        elif kind=='request':
            text = event['text']
            success = event['answer'].get('outcome')=='done'
            step = control['plan']['steps'][index]
            # Toolkit 1.13.0 and later complete these replies after join.
            if event['side']=='client' and step.get('channel')=='client-inbox' and success:
                if text.startswith(('open ','create ','connect ')):
                    joined = in_world = True
                elif text.startswith(('disconnect','quit','leave')):
                    in_world = False
            pending = event
        elif kind in ('bundle-result','console-bundle'):
            data = event['result']
            name = criteria.get(index)
            spec = control['criteria'].get(name,{})
            if 'refusal' in spec:
                step = control['plan']['steps'][index]
                ok = (in_world and checks[name]=='unresolved'
                      and refusal_matches(pending,event,step,spec['refusal']))
                checks[name] = 'passed' if ok else 'failed'
                failed |= not ok
                pending = None
                continue
            ok = zero(data.get('failed')) and not data.get('failures') and all(
                row.get('outcome')=='pass' for row in data.get('assertions',[]))
            failed |= not ok
            if index in criteria and kind=='bundle-result':
                step = control['plan']['steps'][index]
                proof = (data.get('requestId'),step['text'],event['side'])
                if not ok:
                    checks[criteria[index]] = 'failed'
                elif (in_world and pending and pending['answer'].get('outcome')=='done'
                      and (pending['answer']['id'],pending['text'],pending['side'])==proof
                      and data.get('bundle')==step['text'][4:]
                      and data.get('channel')=='inbox'):
                    name = criteria[index]
                    checks[name] = assertion(data,control['criteria'][name])
            pending = None
    planned = sum(step.get('action')=='start' for step in control['plan']['steps'])
    startup = bool(launched) and launched==ready and len(ready)==planned
    shutdown = bool(launched) and launched==stopped
    passed = result['status']=='passed'
    qualified = (not simulated and passed and shutdown and joined and not failed and not interrupted
                 and discovered=='matched' and all(v=='passed' for v in checks.values()))
    return dict(simulated=simulated,launched=bool(launched),joined=joined,shutdown=shutdown,
                startupReady=startup,supervisorPassed=passed,
                discovery=discovered,interrupted=interrupted,assertionFailed=failed,criteria=checks,
                verifiedCriteria=sorted(checks) if qualified else [])


def evidence_hashes(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in tree(folder)}


def supervise(gate,work,metrics):
    control = gate.control
    try:
        session = Session(gate.root,control['plan'],job_factory=lambda:GuardedJob(gate,session))
        validate(control)
        gate.check()
        with (work/'events.log').open('x',encoding='utf-8') as log,redirect_stdout(log):
            result = session.run()
    except RuntimeErrorDetail as exc:
        raise ValueError(str(exc)) from exc
    folder = session.evidence
    hashes = evidence_hashes(folder)
    require(read(folder/'result.json')==result and read(folder/'events.json')==session.events
            and read(folder/'plan.json')==control['plan']
            and hashes['runtime.json']==gate.receipt['manifestSha256'], "managed run evidence mismatch")
    versions,discovered = discovery(folder,gate.receipt,session.events,session)
    summary = outcome(session.events,control,result,JOB_TYPE is not Job,discovered)
    record = dict(schema=1,runId=work.name,controlDigest=fingerprint(control),preparation=gate.reference,
                  revision=gate.revision,evidence=folder.name,files=hashes,result=result,
                  clientDiscovery=versions,outcome=summary)
    publish_bytes(work/'run.json',canonical(record))
    response = dict(runId=work.name,runDigest=fingerprint(record),outcome=summary,revision=gate.revision)
    if (not summary['supervisorPassed'] or not summary['shutdown'] or
            summary['assertionFailed'] or discovered=='mismatch' or
            any(v!='passed' for v in summary['criteria'].values())):
        response['findings'] = [finding(4,[],"managed session failed or evidence incomplete",
                                        "inspect the private run record and supervisor logs")]
    return response


def review_run(gate):
    ctl = gate.control
    require('runId' in ctl and 'runDigest' in ctl, "pin both the run and its digest")
    work = gate.store.home/'runs'/operation_id(ctl['runId'])
    record = read(work/'run.json')
    require(fingerprint(record)==digest(ctl['runDigest']) and match(work/'run.json',canonical(record))
            and record['runId']==work.name and record['revision']==gate.revision
            and record['preparation']==gate.reference, "unrelated or altered managed run")
    require(sha(work/'control.json')==record['controlDigest'], "run control changed")
    folder = gate.root/'evidence'/identifier(record['evidence'])
    require(evidence_hashes(folder)==record['files'], "session evidence changed")
    require(record['result']['status']=='passed' and record['outcome']['shutdown']
            and not record['outcome']['assertionFailed'] and record['outcome']['discovery']!='mismatch'
            and all(v=='passed' for v in record['outcome']['criteria'].values()), "run did not pass")
    return dict(runId=work.name,runDigest=ctl['runDigest'],outcome=record['outcome'])
