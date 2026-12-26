"""Strike during low shot, high shot and charge. Same events as T263b and T267b."""
from probe import *
import test_stage4
rev,region=sys.argv[1:3]
extend='--return' in sys.argv
d=Path(f'build/stg1a-rooftops-20261212/{rev}-{region}')
out=(ROOT/'edge-tests' if 'desert' in sys.argv else ROOT/'reentry' if extend else ROOT)/f'{rev}-{region}'/'ring'
out.mkdir(parents=True,exist_ok=True)
symbols={s[2]:int(s[0],16)&65535 for line in (d/'build/stage4b3.mmd.elf.sym').read_text().splitlines() if len(s:=line.split())==3 and s[1] in ('b','B','A')}
pal=region=='PAL'
system='build/campaign-save-pal-20261203/system' if pal else 'build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us'
sys.argv=['stage4','--artifacts',str(d),'--output',str(out),'--system',system,'--cue',str(d/'valis3.cue'),'--core','build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll']
if pal:sys.argv.append('--pal')
original=gx.main
class End(Exception):pass
def capture(before_frame,after_frame):
    old=gx.event_pressed
    ram=active=0
    rec=Record(out,'player_x player_hp hp tick pose flash'.split())
    def byte(k):return ct.c_ubyte.from_address(ram+(symbols[k]^1)).value
    def x():return ct.c_ushort.from_address(ram+symbols['stage_player']).value
    def keys(events,n,k):
        if not active:return old(events,n,k)
        if extend and n>10764:return k==gx.BUTTONS['right']
        return (k==gx.BUTTONS['right'] and x()<1422 or
                k==gx.BUTTONS['a'] and n in (10451,10462,10473,10600,10611,10622,10690,10702,10714,10726))
    gx.event_pressed=keys
    def before(c,n):
        nonlocal ram
        global core
        core=c
        ram=c.retro_get_memory_data(2)
        before_frame(c,n)
    def after(n,video):
        nonlocal active
        if not active:after_frame(n,video)
        if n<10000:return
        assert n<11100
        if byte('ice_active')==2 and not active:active=n
        if not active or n<10448:return
        def enemy(offset):return ct.c_ubyte.from_address(ram+((symbols['stage_enemies']+offset)^1)).value
        tick=ct.c_uint16.from_address(ram+symbols['guard_tick']).value
        assert ct.c_ubyte.from_address(ram+0xf501).value==31
        rec.frame(core,n,video,[x(),byte('stage_combat'),enemy(20),tick,byte('guard_pose'),enemy(23)],True)
        if n==(11063 if extend else 10764):raise End()
    try:original(before_frame=before,after_frame=after)
    finally:rec.close()
gx.main=capture
try:test_stage4.main()
except End:print('OK',rev,region,'ring')
else:raise RuntimeError('ring missed')
