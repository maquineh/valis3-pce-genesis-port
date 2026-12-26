"""Controller-only routes. Invoke with revision, region, route."""
from probe import *
from importlib import import_module
rev,region,route=sys.argv[1:]
pal=region=='PAL'
disc=Path(f'build/stg1a-rooftops-20261212/{rev}-{region}')
out=ROOT/f'{rev}-{region}'
dest=out/('check-'+route)
system='build/campaign-save-pal-20261203/system' if pal else 'build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us'
args=['--core','build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll','--system',system,'--cue',str(disc/'valis3.cue'),'--output',str(dest)]
module={'stage5':'gallery','stage4':'stage4a','castle':'stage3b','observe':'stage3b','roof':'stage1a','keep':'stg2boss'}[route]
sym={a[2]:int(a[0],16)&65535 for line in (disc/f'build/{module}.mmd.elf.sym').read_text().splitlines() if len(a:=line.split())==3 and a[1] in ('b','B','A')}
def byte(k,i=0):return ct.c_ubyte.from_address(ram+((sym[k]+i)^1)).value
def word(k,i=0):return ct.c_ushort.from_address(ram+sym[k]+i).value
start=0
recs={}
def sample(name,n,video,*args):
    if name not in recs:
        recs[name]=Record(out/name,'hp tick pose flags'.split())
    recs[name].frame(engine,n,video,args,n%6==0 or name=='ashura' and args[1] in range(95,215,2))
peak=(0,0)
def observe(n,video):
    global start,peak
    if n<2450:return
    colors=visible(video)
    if colors>peak[0]:peak=(colors,n)
    assert colors<=61,(n,colors)
    scene=ct.c_ubyte.from_address(ram+0xf501).value
    if route=='stage5' and scene==28 and byte('duel') and not byte('warning'):
        flags=[byte('opening'),byte('orbit_mask'),word('orbit_tick')]+[[byte('volleys',i*66+64),byte('volleys',i*66+65)] for i in range(4)]
        sample('glames',n,video,byte('enemies',8),word('attack_age'),byte('boss_pose'),json.dumps(flags))
    if route=='stage4' and scene==31:
        # Compare all frames, including entrance, before guard_load and exit.
        if 'desert' not in recs:recs['desert']=Record(out/'desert',['active'])
        recs['desert'].frame(engine,n,video,[byte('ice_active')],True)
    if route=='stage4' and scene in (31,33) and byte('ice_active')==(2 if scene==31 else 1):
        key='guard' if scene==31 else 'ice'
        sample('guard' if scene==31 else 'ashura',n,video,byte('stage_enemies',20),word(key+'_tick'),byte(key+'_pose'),byte(key+'_load'))
    if route in ('castle','observe') and scene==36 and byte('trial') and word('camera_y')==288 and n<=13080:
        sample('trial' if route=='castle' else 'sword',n,video,byte('enemies',8),byte('guard_tick'),byte('guard_pose'),byte('cleared'))
    if route=='roof' and n>=5500:
        if not start and video[0]==320 and word('stage1a_room2_script_tick')==1027 and word('roof_boss',6)==80 and colors>10:start=n
        if start and word('roof_arena') and word('roof_boss',6) and word('roof_boss',4)>40:
            sample('roof',n,video,word('roof_boss',6),word('roof_boss',4),byte('roof_cast'),word('roof_orb_time'))
    if route=='keep' and word('intro_tick')==1022:
        sample('keep',n,video,byte('boss_hp'),byte('boss_shoot'),byte('fire',5),word('fire'))
def init(c,n):
    global ram,engine
    engine=c
    ram=c.retro_get_memory_data(2)
original=gx.main
def with_capture(before_frame,after_frame):
    def before(c,n):
        init(c,n)
        before_frame(c,n)
    def after(n,video):
        after_frame(n,video)
        observe(n,video)
    original(before_frame=before,after_frame=after)
def play():
    if route not in ('roof','keep'):
        gx.main=with_capture
        sys.argv=[route,*args,'--artifacts',str(disc),'--source']
        if pal:sys.argv.append('--pal')
        if route=='stage5':sys.argv.append('--spells')
        if route=='observe':sys.argv.append('--observe-trial')
        import_module('test_'+('castle' if route=='observe' else route)).main()
        return
    roof=route=='roof'
    sys.argv=[route,*args,'--script-only','--frames',str((7510 if pal else 8500) if roof else 4100),'--no-audio-file','--expect-video',region.lower()]
    for event in ['600:start:4','2230:left:4','2340:start:4']+(['2255:left:4','2280:left:4','2480:right:1150'] if roof else []):sys.argv.extend(['--event',event])
    if roof:
        from stg1a_roof_route import approach
        def scale(x):return round(x*5/6) if pal else x
        actions=[(-1,'right',1303),(1230,'up',58)]
        for ev in approach()[5:]:
            t,k,l=ev.split(':')
            actions.append((int(t)-4161,k,int(l)))
        actions += [(t,'a',1) for t in range(1315,1960,28)]
        old=gx.event_pressed
        def control(events,n,key):
            if not start:return old(events,n,key)
            return any(key==gx.BUTTONS[k] and scale(t)<=n-start<max(scale(t)+1,scale(t+l)) for t,k,l in actions)
        gx.event_pressed=control
    original(before_frame=init,after_frame=observe)
try: play()
finally:
    for rec in recs.values():rec.close()
    print('PEAK',peak,'traces',list(recs))
assert len(recs)==(3 if route=='stage4' else 1)
print('OK',rev,region,route)
