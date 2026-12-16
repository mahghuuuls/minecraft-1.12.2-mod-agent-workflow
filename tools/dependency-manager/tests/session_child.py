"""Inert local protocol fixture. Never starts Java or opens a network connection."""
import json
from pathlib import Path
import sys
import time

side,mode = sys.argv[1:]
if side=='server':
    print('Done (0.1s)!',flush=True)
    for line in sys.stdin:
        if line.strip()=='stop':
            break
else:
    config = Path('config/devtool')
    inbox = config/'client-inbox'
    inbox.mkdir(exist_ok=True)
    (inbox/'status.json').write_text(json.dumps(dict(startedAtMillis=int(time.time()*1000))))
    while True:
        for folder in (inbox,config/'inbox'):
            for req in folder.glob('*.req'):
                text = req.read_text().strip()
                answer = dict(request=text,id=req.stem,outcome='done')
                if text.startswith('open '):
                    world = config/'inbox'
                    world.mkdir(exist_ok=True)
                    (world/'status.json').write_text('{}')
                if text.startswith('run '):
                    report = config/'results'/(req.stem+'.json')
                    report.parent.mkdir(exist_ok=True)
                    proof = dict(predicate='player.health',expected='20.00',observed='20.00',outcome='pass')
                    if mode=='fail':
                        proof.update(outcome='fail',observed='18.00')
                    report.write_text(json.dumps(dict(bundle=text[4:],requestId=req.stem,channel='inbox',
                                                       stoppedEarly='false',tolerated='0',assertions=[proof],
                                                       failures=[],failed=str(int(mode=='fail')))))
                    answer['resultFile'] = report.name
                req.unlink()
                req.with_suffix('.tmp').write_text(json.dumps(answer))
                req.with_suffix('.tmp').rename(req.with_suffix('.result.json'))
                if text in ('quit','client quit'):
                    time.sleep(.25)
                    sys.exit(0)
        time.sleep(.02)
