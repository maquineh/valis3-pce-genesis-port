from proof import *
from concurrent.futures import ProcessPoolExecutor
import traceback
def run(pair):
    v,k=pair
    try:
        d=folder(v,k)
        path=d/'checked'
        log=ROOT/f'{source(k)}-{FINAL}-{v}-{k}.log'
        for i in range(180):
            if log.exists() and log.read_text(encoding='utf8').splitlines()[-1:]==[f"OK {FINAL} {v} {k.replace('-',' ')}"]:break
            time.sleep(4)
        else:raise RuntimeError(log)
        if path.exists():
            assert not json.loads((path/'metrics.json').read_text())['errors']
        else:
            assert not inspect(v,k,source(k),FINAL,'checked')
        return 'PASS '+v+' '+k
    except Exception:
        return f'FAIL {v} {k}\n'+traceback.format_exc()
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        result=[]
        for status in pool.map(run,[(v,k) for k in names for v in reversed(REGIONS)]):
            result.append(status)
            print(status,flush=True)
    assert all(line.startswith('PASS') for line in result)
