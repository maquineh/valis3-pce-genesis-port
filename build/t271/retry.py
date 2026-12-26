"""Retry STG4B through input only. Walk into the guardian, then release the pad."""
from probe import *
import test_stage4
rev,region=sys.argv[1:3]
extend='--return' in sys.argv
d=Path(f'build/stg1a-rooftops-20261212/{rev}-{region}')
out=(ROOT/'edge-tests' if 'desert' in sys.argv else ROOT/'reentry' if extend else ROOT)/f'{rev}-{region}'/'life'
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
    ram=active=dead=restart=0
    rec=Record(out,['player_x','hp','ice','load'])
    def byte(k):return ct.c_ubyte.from_address(ram+(symbols[k]^1)).value
    def x():return ct.c_ushort.from_address(ram+symbols['stage_player']).value
    def keys(events,n,k):
        if not active:return old(events,n,k)
        if extend and n>10561:return k==gx.BUTTONS['right']
        return k==gx.BUTTONS['right'] and x()<1472 and not dead
    gx.event_pressed=keys
    def before(c,n):
        nonlocal ram
        global core
        core=c
        ram=c.retro_get_memory_data(2)
        before_frame(c,n)
    def after(n,video):
        nonlocal active,dead,restart
        if not active:after_frame(n,video)
        if n<10000:return
        assert n<11300,(n,active,dead,restart)
        ice=byte('ice_active')
        hp=byte('stage_combat')
        if ice==2 and not active:active=n
        if not active:return
        if not hp and not dead:dead=n
        if dead and not ice and hp==24 and x()<=34 and not restart:restart=n
        assert ct.c_ubyte.from_address(ram+0xf501).value==31
        rec.frame(core,n,video,[x(),hp,ice,byte('guard_load')],True)
        if restart and n>=restart+(390 if extend else 20):
            print('RETRY',rev,region,'active',active,'dead',dead,'restart',restart,'end',n)
            raise End()
    try:original(before_frame=before,after_frame=after)
    finally:rec.close()
gx.main=capture
try:test_stage4.main()
except End:print('OK',rev,region,'retry')
else:raise RuntimeError('retry missed')
