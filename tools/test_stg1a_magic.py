"""US Genesis Plus GX integration check for all rooftop rewards and fire damage."""
import argparse
import ctypes as ct
from pathlib import Path
import struct
import sys

import test_megacd_libretro as retro
from stg1a_pointer import RoofPointer, pointer_word


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output directory')
    syms = args.artifacts/'build/stage1a.mmd.elf.sym'
    ptr = RoofPointer(syms)
    addresses = {p[2]: int(p[0],16) & 65535 for line in syms.read_text().splitlines()
                 if len(p := line.split()) == 3 and p[1] == 'b'}
    from stg1a_roof_route import ROOF_EVENTS
    events = ['600:start:4','2230:left:4','2255:left:4','2280:left:4','2325:start:4'] + [
        e.replace('5268:', '5298:').replace('5378:', '5408:').replace('2893','2923')
        for e in ROOF_EVENTS if int(e.split(':')[0]) < 5442]
    # Jump through the opened stars, then slide under the second sign.
    events.extend(['4415:b:18','4634:b:15','5006:b:19','5079:b:19','5143:b:19',
                   '5233:b:19','5460:down:1200'])
    for n in (5452,5500,5700,5930,6150,6370,6590):
        events.extend([f'{n}:up:1',f'{n}:a:1'])
    positions = {}
    boss = {}
    hidden = []
    stars = [(248,160),(392,128),(520,112),(680,112),(744,112),(840,128),
             (936,112),(1032,112),(1272,128),(1384,128),(1480,128),(1640,96)]
    clicks = []
    samples = {}
    assert pointer_word((12,15),(1500,896)) == 0

    def before(core, frame):
        if frame < 4210:
            return
        ram = ct.string_at(core.retro_get_memory_data(2),65536)
        def word(name, delta=0):
            return struct.unpack_from('<H',ram,addresses[name]+delta)[0]
        if stars and frame >= 4220 and (not clicks or frame-clicks[-1]>=30):
            x,y = stars[0]
            x -= word('stage1a_stream_base_column')*8 + 4
            if 0 <= x < 300:
                ptr.click(core,(x*4,y*4),(1280,896))
                stars.pop(0)
                clicks.append(frame)
        if 60 <= ram[addresses['roof_vanish']^1] < 180:
            hidden.append(frame)
        positions[frame]=word('roof_boss'), word('roof_open'), word('roof_rng')
        boss[frame] = word('roof_boss',6)
        samples[frame] = (ram[0xf502],ram[0xf507],word('roof_spell_hits'),
                          ram[0xf505],ram[0xf506],struct.unpack_from('<H',ram,0xf51e)[0],ram[0xf503],ram[addresses['cast_frame']^1],ram[addresses['fire_age']^1])

    sys.argv = ['test','--core',str(args.core),'--system',str(args.system),
                '--cue',str(args.cue),'--output',str(args.output),'--frames','7500',
                '--script-only','--no-audio-file']
    for event in events:
        sys.argv.extend(['--event',event])
    for frame in (4390,4430,4700,5255,5451,5454,5459,5466,5491,5507,5523,5900,6200,6750,7080,7180,7280,7340,7410,7470):
        sys.argv.extend(['--capture',str(frame)])
    retro.main(before_frame=before)
    assert len(clicks) == 12
    for i, frame in enumerate(clicks):
        bit = 8 << i
        assert positions[frame+4][1] & bit
        assert not samples[frame+4][5] & bit, ('remote pickup', i)
        collected = next(n for n in range(frame+5,5400) if samples[n][5] & bit)
        before, after = samples[collected-1], samples[collected]
        if i in (1,9):
            assert after[3] == before[3]+1
        elif i == 4:
            assert before[1] == 255 and after[1] == 7
        elif i == 10:
            assert after[6] == before[6]+4
        elif i == 11:
            assert after[4] == before[4]+1
        else:
            assert after[0] == min(24, before[0]+(8 if i in (5,8) else 2))
    assert samples[5400][3:6] == (3,4,32763)
    assert samples[5505][-2:] == (53,0) and samples[5506][-2:] == (54,1)
    assert samples[5452][0] == 24 and samples[5507][0] == 20
    changes = [h for n,h in boss.items() if 5452<n<=6800 and h!=boss[n-1]]
    assert changes == list(range(76,-1,-4)), changes
    returns=[n for n in hidden if n-1 not in hidden]
    assert returns
    for start in returns:
        assert [t for t in hidden if start<=t<=start+120] == list(range(start,start+120))
        assert len({boss[t] for t in range(start,start+120)}) == 1
        # $7A06 advances the seed before $8336 selects the side at vanish=60.
        triple = positions[start+118][2]*3
        low = triple & 255
        side = ((triple >> 8)+low+(low>=127)) & 32
        assert positions[start+120][0] == (2032 if side else 1808)
        print('return',start+120,positions[start+120][0])
    print('PASS: 12 physical pickups, both upgrades, MP, release, teleport side and 20 flame hits')


if __name__ == '__main__':
    main()
