"""T271. Run from boot using pad events only. No writes to emulated memory."""
from probe import *
import test_stage4
rev,region,route=sys.argv[1:4]
disc=Path(f'build/stg1a-rooftops-20261212/{rev}-{region}')
out=ROOT/f'{rev}-{region}'/route
out.mkdir(parents=True)
sym={s[2]:int(s[0],16)&65535 for line in (disc/'build/stage4b3.mmd.elf.sym').read_text().splitlines() if len(s:=line.split())==3 and s[1] in ('b','B','A')}
pal=region=='PAL'
system='build/campaign-save-pal-20261203/system' if pal else 'build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us'
sys.argv=['stage4','--artifacts',str(disc),'--output',str(out),'--system',system,'--cue',str(disc/'valis3.cue'),'--core','build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll']
if pal:sys.argv.append('--pal')
original=gx.main
class End(Exception):pass
def capture(before_frame,after_frame):
    old=gx.event_pressed
    ram=active=dead=restart=0
    rec=Record(out,'x y hp inv dead timer ice load tick pose boss flash ticks bank pending rising camera buttons'.split())
    def byte(k,i=0):return ct.c_ubyte.from_address(ram+((sym[k]+i)^1)).value
    def word(k,i=0):return ct.c_ushort.from_address(ram+sym[k]+i).value
    def pads(n):
        if dead:return 'right'
        x=word('stage_player')

        if 10650<=n<=10667:return 'b'
        if 10512<=n<10737:return 'left' if x>1376 else ''
        if route=='summon':
            if n>=10772 and x>1384:return 'left'
            return 'right' if n<10772 and x<1422 else ''
        if route=='red':
            if n==10892:return 'a'
            return 'right' if x<1422 or n>=10870 and x<1432 else ''
        start=int(route[4:])
        return 'right' if x<1422 or n>=10750 and x<1432 or n>=start else ''
    def keys(events,n,k):
        if not active:return old(events,n,k)
        return gx.BUTTONS.get(pads(n))==k
    gx.event_pressed=keys
    def before(c,n):
        nonlocal ram
        global core,buttons
        core=c
        ram=c.retro_get_memory_data(2)
        before_frame(c,n)
        buttons=pads(n) if active else ''
    prev=None
    def after(n,video):
        nonlocal active,dead,restart,prev
        if not active:after_frame(n,video)
        if n<10000:return
        assert n<11400,(n,active,dead,restart)
        ice=byte('ice_active')
        hp=byte('stage_combat')
        if ice==2 and not active:active=n
        if not active:return
        x=word('stage_player')
        if not hp and not dead:dead=n
        if dead and not ice and hp==24 and x<=34 and not restart:restart=n
        assert ct.c_ubyte.from_address(ram+0xf501).value==31
        rising=[(byte('rising',i),byte('rising',i+1)) for i in range(0,12,2)]
        row=[x,word('stage_player',2),hp,*[byte('stage_combat',i) for i in (1,5,6)],ice,byte('guard_load'),word('guard_tick'),byte('guard_pose'),byte('stage_enemies',20),byte('stage_enemies',23),byte('boss_color_ticks'),byte('guard_palette',1),byte('guard_palette'),json.dumps(rising),word('camera_x'),buttons]
        if hp!=prev or n in (10769,10798,10800,10859):
            print(n,row,flush=True)
            prev=hp
        rec.frame(core,n,video,row,bool(n>=10740 or dead))
        if restart and n>=restart+390:
            print('RETRY',rev,region,route,'active',active,'dead',dead,'restart',restart,'end',n)
            raise End()
    try:original(before_frame=before,after_frame=after)
    finally:rec.close()
gx.main=capture
try:test_stage4.main()
except End:print('OK',rev,region,route)
else:raise RuntimeError('retry missed')



