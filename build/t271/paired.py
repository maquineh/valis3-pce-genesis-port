import time
from repeat import *
jobs=[(v,k,'turn' if k.isdigit() else 'scout') for k in ('life','red','10787','ring','ice','10789') for v in REGIONS]
for v,k,tag in jobs:
    name=k+'-'+k
    for rev in ('t270h',FINAL):
        log=ROOT/f'{tag}-{rev}-{v}-{name}.log'
        limit=time.monotonic()+2100
        while True:
            status=log.read_text('utf8').splitlines()[-1:] if log.exists() else []
            if status and status[-1].startswith('OK '):break
            if time.monotonic()>limit or status and 'Error' in status[0]:raise RuntimeError((log,status))
            time.sleep(5)
    out=ROOT/tag/f'{FINAL}-{v}'/name/'audit2'/'metrics.json'
    if out.exists() and not json.loads(out.read_text())['errors']:continue
    print('Checking',v,k,flush=True)
    inspect(v,name,tag,FINAL,'audit2')
print('Completed',len(jobs))

