"""Two STAGE4B3 deaths, one cold boot. All emulation state access is read-only."""
from probe import *
import test_stage4
rev,region,first,second,tag=sys.argv[1:]
dest=ROOT/tag/f'{rev}-{region}'/(first+'-'+second)
dest.mkdir(parents=True)
disc=Path(f'build/stg1a-rooftops-20261212/{rev}-{region}')
sym={s[2]:int(s[0],16)&65535 for line in (disc/'build/stage4b3.mmd.elf.sym').read_text().splitlines() if len(s:=line.split())==3 and s[1] in ('b','B','A')}
pal=region=='PAL'
system='build/campaign-save-pal-20261203/system' if pal else 'build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us'
sys.argv=['stage4','--artifacts',str(disc),'--output',str(dest),'--system',system,'--cue',str(disc/'valis3.cue'),'--core','build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll']
if pal:sys.argv.append('--pal')
original=gx.main
class End(Exception):pass
def capture(before_frame,after_frame):
    old=gx.event_pressed
    locks=[];deaths=[];respawns=[]
    seed_jumps={32+2*i:h for i,h in test_stage4.route('b2')[1]}
    jumps=seed_jumps.copy()
    hold=prev=0
    print('JUMPS',jumps,flush=True)
    def byte(k,i=0):return ct.c_ubyte.from_address(ram+((sym[k]+i)^1)).value
    def word(k,i=0):return ct.c_ushort.from_address(ram+sym[k]+i).value
    def decide(n):
        nonlocal hold
        if not locks:return [k for k,i in gx.BUTTONS.items() if old((),n,i)]
        x=word('stage_player')
        if len(deaths)==len(locks):
            if len(deaths)==1 and first=='life' and n<=10561:return []
            if len(deaths)==1 and first=='ring' and n<=10764:return ['right'] if x<1422 else []
            if len(respawns)==len(deaths) and word('stage_player',6) and x in jumps:
                hold=n+jumps.pop(x)
            return ['right']+(['b'] if n<hold else [])
        mode=first if len(locks)==1 else second
        t=n-locks[-1]+10378
        if len(locks)==2 and mode in ('10787','10789') and t>=10808:
            target=1432 if mode=='10787' else 1472
            if t in (10892,11053,11131):return ['a']
            return ['left'] if x>target else ['right'] if x<target else []
        if mode=='life':return ['right'] if x<1472 else []
        if mode=='ring':
            return (['right'] if x<1422 else [])+(['a'] if t in (10451,10462,10473,10600,10611,10622,10690,10702,10714,10726) else [])
        if 10650<=t<=10667:return ['b']
        if 10512<=t<10737:return ['left'] if x>1376 else []
        if mode in ('red','ice'):
            if t==10892:return ['up','a'] if mode=='ice' else ['a']
            return ['right'] if x<1422 or t>=10870 and x<1432 else []
        return ['right'] if x<1422 or t>=10750 and x<1432 or t>=int(mode) else []
    def keys(events,n,k):
        if not locks:return old(events,n,k)
        return k in keyset
    gx.event_pressed=keys
    def before(c,n):
        global ram,core,keyset,buttons
        core=c
        ram=c.retro_get_memory_data(2)
        before_frame(c,n)
        buttons=decide(n)
        keyset={gx.BUTTONS[k] for k in buttons}
    raw=(dest/'video.gxz').open('xb',buffering=1024*1024)
    table=(dest/'trace.csv').open('x',newline='')
    w=csv.writer(table)
    w.writerow('n x y hp inv dead timer ice load tick pose boss flash ticks bank pending rising camera buttons lives campHP mana power speed magic clock flags seed clear shot guardX timerS poseS alive zone bolts swords sand iceLoad iceTick icePose iceClear icePage fx kind colors'.split())
    last=None
    def after(n,video):
        nonlocal prev,jumps,last
        if not locks:after_frame(n,video)
        if n<9597 or not locks and n< (9597 if pal else 9615):return
        scene=byte('next_module')
        if scene!=31:
            print('NEXT',n,scene,byte('campaign_items',5),flush=True)
            if len(deaths)==2 and not byte('campaign_items',5):raise End()
            assert scene==31
        hp=byte('stage_combat')
        ice=byte('ice_active')
        if ice==2 and len(locks)==len(respawns):locks.append(n)
        if not hp and prev and len(deaths)<len(locks):deaths.append(n)
        if hp==24 and len(respawns)<len(deaths):
            respawns.append(n);jumps=seed_jumps.copy()
        x=word('stage_player')
        seq=lambda k,a:bytes(byte(k,i) for i in a).hex()
        row=[n,x,word('stage_player',2),hp,*[byte('stage_combat',i) for i in (1,5,6)],ice,byte('guard_load'),word('guard_tick'),byte('guard_pose'),byte('stage_enemies',20),byte('stage_enemies',23),byte('boss_color_ticks'),byte('guard_palette',1),byte('guard_palette'),seq('rising',range(12)),word('camera_x'),'+'.join(buttons),byte('campaign_items',5),*[byte('campaign_items',i) for i in range(5)],word('campaign_clock'),seq('campaign_items',range(6,48)),word('guard_seed'),byte('guard_clear'),byte('guard_shot'),word('guard_x'),byte('summon_timer'),byte('summon_pose'),byte('stage_enemies',21),word('zone_base'),seq('column_shots',range(6,48,8)),seq('swords',[10*i+j for i in range(3) for j in (6,7,9)]),seq('sand',range(4,60,6)),byte('ice_load'),word('ice_tick'),byte('ice_pose'),byte('ice_clear'),byte('ice_page'),byte('magic_fx'),byte('magic_kind'),visible(video)]
        w.writerow(row)
        if hp!=prev or n in locks or n%500==0 or n==10894:print(row[:25],flush=True)
        prev=hp
        width,height,pitch,fmt,pic=video
        assert (width,height,fmt)==(256,224,2)
        rgb=np.ndarray((height,width),'<u2',pic,strides=(pitch,2))
        block=np.frombuffer(serialize(core)+rgb.tobytes(),dtype='u1')
        chunk=zlib.compress(block if last is None else block^last,1)
        raw.write(struct.pack('<I',len(chunk)));raw.write(chunk)
        last=block
        assert n<14500,(n,locks,deaths,respawns)
        if len(respawns)==2 and n>=respawns[-1]+390:raise End()
    try:original(before_frame=before,after_frame=after)
    finally:
        raw.close();table.close()
        print('EVENTS',locks,deaths,respawns,flush=True)
gx.main=capture
try:test_stage4.main()
except End:print('OK',rev,region,first,second)
else:raise RuntimeError('missed')

