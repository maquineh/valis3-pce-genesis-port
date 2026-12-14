"""US Genesis Plus GX integration check for fire persistence and tracking."""
import argparse
import ctypes as ct
from pathlib import Path
import struct
import sys

import test_megacd_libretro as retro



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output directory')
    syms = args.artifacts/'build/stage1a.mmd.elf.sym'

    addresses = {p[2]: int(p[0],16) & 65535 for line in syms.read_text().splitlines()
                 if len(p := line.split()) == 3 and p[1] == 'b'}
    # Controlled inventory at the roof entrance. Wait past two age wraps,
    # then walk into the first flyer's detection range without attacking.
    events=['600:start:4','2230:left:4','2255:left:4','2280:left:4','2340:start:4',
            '2540:right:1550','2790:up:400','2580:a:1','2600:b:10',
            '4230:up:1','4230:a:1','4900:right:180','5015:b:19']
    samples={}
    def before(core, frame):
        if frame<4220: return
        ram=(ct.c_ubyte*65536).from_address(core.retro_get_memory_data(2))
        if frame==4220:
            ram[0xf502],ram[0xf507]=24,7
        live=sum(ram[(addresses['flames']+i*6+5)^1] for i in range(4))
        hits=struct.unpack_from('<H',ram,addresses['roof_spell_hits'])[0]
        samples[frame]=(ram[addresses['fire_age']^1],live,hits)
    sys.argv = ['test','--core',str(args.core),'--system',str(args.system),
                '--cue',str(args.cue),'--output',str(args.output),'--frames','5150',
                '--script-only','--no-audio-file']
    for event in events:
        sys.argv.extend(['--event',event])
    for frame in (4290,4899,5010,5070):
        sys.argv.extend(['--capture',str(frame)])
    retro.main(before_frame=before)
    print([(n,samples[n]) for n in range(4290,5150,80)])
    assert all(samples[n][0] and samples[n][1]==4 for n in range(4290,4900))
    assert any(samples[n][2] for n in range(4900,5150))
    print('PASS: four persistent swords and reacquisition')

if __name__=='__main__':
    main()
