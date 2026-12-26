"""Final cross-checks. Run after regression.py, proof.py, boards.py and ledger.py."""
from proof import *
from memory import symbols
import re,shutil
def sha(p):
    with p.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def col(name):return table(OUT/f'{name}.csv')
def verify():
    assert FINAL=='t271f'
    checks=(OUT/'confirmed/results.txt').read_text().strip().splitlines()
    assert len(checks)==18 and all(l.endswith(' 0') for l in checks)
    assert (OUT/'confirmed.log').read_text().startswith('OK')
    assert len(col('twice'))==18 and sum(int(r['frames']) for r in col('twice'))==52388
    assert len(col('banks'))==19168 and len(col('reloads'))==144
    assert len(col('video-modes'))==18 and {(r['route'],int(r['frame'])) for r in col('video-modes')}=={(k,n) for k in names for n in readmeta('NTSC',k)['returns']}
    assert all((r['diffRGB'],r['fields'])==('13022','colors') for r in col('video-modes'))
    assert len(col('afterlife'))==7038 and all(r['diffRGB']==r['cramWords']=='0' for r in col('afterlife'))
    assert len(col('repeat-dma'))==612 and len(col('coverage'))==18
    assert len(col('reentry'))==1564 and len(col('duels'))==12734
    assert len(col('vram'))==5074 and len(col('columns'))==1 and not col('attributes')
    assert len(col('edges'))==10 and all(r['residual']=='0' and r['diffRGB']=='0' for r in col('edges'))
    base=Path('build/stg1a-rooftops-20261212')
    records0=[];states=[];details=[];register=[];inputs=[];addresses=[];summ=[];routes=[];traces=[]
    for v in REGIONS:
        x0=base/f't270h-{v}';x=base/f'{FINAL}-{v}'
        s=symbols(FINAL,v);prev=symbols('t270h',v)
        for t in ('front','rear','sites','parts','heights','site_count','guard_seed','rising','guard_shot','guard_tick','guard_load','ice_art','guard_palette','boss_color_ticks','stage_enemies','swords','stage_combat','magic_fx','magic_kind','stage_player','campaign_items','campaign_clock'):
            assert s[t]==prev[t]
            register.append([v,'68K',t,f'{s[t]:06X}'])
        for name,offset in [('phase4_room',0),('front',20616),('rear',31368),('heights',37640),('data',37832),('actors',37836),('parts',57036),('sites',58668),('header',58698),('ice_art',58702),('DMA',61210),('endExclusive',77850)]:
            register.append([v,'MMD',name,f'{s["phase4_room"]+offset:06X}'])
        xx=x/'input'
        orig=base/f't271-{v}'/'input'
        files={p.relative_to(xx) for p in xx.rglob('*') if p.is_file()}
        # T271 used the image's cemetery.h. Compare the explicit override to
        # the unmodified project copy saved before T271, plus the 84 shared inputs.
        assert files=={p.relative_to(orig) for p in orig.rglob('*') if p.is_file()}|{Path('src/cemetery.h')}
        changes=set()
        for f in sorted(files):
            a,b=sha(ROOT/'base/cemetery.h' if f==Path('src/cemetery.h') else orig/f),sha(xx/f)
            assert b==sha(Path('game')/f),f
            inputs.append([v,f.as_posix(),a,b])
            if a!=b:changes.add(f.as_posix())
        assert changes=={'src/cemetery.h','src/stage4a_capture.c'}
        for t in ('stage4','stage5','castle','observe','roof','keep'):
            logs=(ROOT/f'{FINAL}-{v}-{t}.log').read_text(encoding='utf8')
            assert logs.strip().endswith(f'OK {FINAL} {v} {t}')
            peak,n=map(int,re.search(r'PEAK \((\d+), (\d+)\)',logs).groups())
            assert peak<=61
            routes.append([v,t,peak,n,'PASS'])
        assert len([r for r in col('poses') if r['region']==v and r['frameMD']])==5
        assert sum(int(r['opaque']) for r in col('poses') if r['region']==v and r['frameMD'])==13992
        for part in ('attack','body'):
            rows=[r for r in col('profiles') if r['region']==v and r['part']==part]
            assert sum(int(r['opaqueCD']) for r in rows)==(13992 if part=='body' else 2243)
            assert not any(int(r['redDifferences'])+int(r['maskDifferences']) for r in rows)
        for k in names:
            d=folder(v,k);out=d/'checked';meta=readmeta(v,k)
            assert meta['paired'] and not meta['errors']
            log=(ROOT/f'{source(k)}-{FINAL}-{v}-{k}.log').read_text(encoding='utf8')
            assert log.strip().endswith(f"OK {FINAL} {v} {k.replace('-',' ')}")
            assert not table(out/'differences.csv')
            aa=table(out/'states.csv')
            assert len(aa)==meta['frames']
            mm=table(out/'memory.csv')
            details.extend(mm)
            for key in ('68K.stack','BIOS.SR','BIOS.PC','Z80.stack','Z80.R'):
                group=[r for r in mm if r['source']==key]
                if not group:continue
                assert v=='PAL'
                addresses+=group
                records0.append([v,k,key,min(r['address'] for r in group),max(r['address'] for r in group),len(set(r['address'] for r in group)),sum(int(r['samples']) for r in group),min(int(r['first']) for r in group),max(int(r['last']) for r in group)])
            assert sum(int(r['samples']) for r in mm)==sum(int(r['words68k'])+int(r['bytesZ80']) for r in aa)
            states.append([v,k,len(aa),sum(bool(int(r['words68k'])) for r in aa),sum(bool(int(r['bytesZ80'])) for r in aa)])
            rows=table(out/'dma.csv')
            for attempt,n in enumerate(meta['locks'],1):
                lst=[r for r in rows if int(r['attempt'])==attempt]
                assert len(lst)==17
                for i,r in enumerate(lst):
                    st=0 if not i else 768+992*(i-1)
                    assert int(r['sourceHex'],16)==s['phase4_room']+61210+st
                    assert int(r['frame'])==n+max(0,i-1) and int(r['step'])==i
                    assert (int(r['tile']),int(r['count']))==((976+31*(i-1),31) if i else (448,24))
            r0,r1=[r for r in col('sha256') if r['region']==v and r['route']==k]
            assert all(r0[f]==r1[f] for f in ['SAT','CRAM','VRAM','VDP'])
            assert (r0['RGB565']!=r1['RGB565'])==((v,k)==('PAL','ring-ring'))
            for ref in ('t270h',FINAL):
                f=folder(v,k,ref)
                traces.append([v,k,ref,sha(f/'trace.csv'),sha(f/'video.gxz')])
    assert len(details)==len(addresses)
    write('addresses.csv','region space field hex',register)
    write('inputs.csv','region file baseSHA256 finalSHA256',inputs)
    write('routes.csv','region route colors frame status',routes)
    write('state-deltas.csv','region route frames changedStackFrames changedZ80Frames',states)
    write('memory.csv','region route source firstAddress lastAddress locations samples firstFrame lastFrame',records0)
    write('memory-detail.csv',' '.join(details[0]),[list(row.values()) for row in details])
    write('captures.csv','region route revision traceCSV videoGXZ',traces)
    for name in ['changes.csv','before.png']:
        shutil.copyfile(folder('PAL','ring-ring')/'checked'/name,OUT/name)
    assert len(col('changes'))==13 and np.array_equal(np.array(Image.open(OUT/'before.png')),np.array(img('PAL','ring-ring',12019,'t270h')))
    files=table(OUT/'confirmed/dist-after.csv')
    assert len(files)==156 and files==table(ROOT/'dist-before.csv')
    assert {Path(r['Path']).resolve():r['Hash'] for r in files}=={p.resolve():sha(p).upper() for p in Path('dist').rglob('*') if p.is_file()}
    print('PASS',len(inputs)//2,'build inputs per region,',len(routes),'routes,',len(files),'dist hashes')
    print('18 double deaths, 18 regression checks, 36 captures')
if __name__=='__main__':verify()
