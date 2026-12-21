"""Match each visible GX movie image against an independently decoded frame."""
import argparse
import ctypes as ct
import hashlib
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx
from verify_story_stream import frames
from stg1a_roof_route import ROOF_EVENTS, pal_roof


def digest(rgb):
    return hashlib.sha256(rgb.tobytes()).digest()


def reference(track):
    path=Path(__file__).resolve().parents[1]/'game/res/gfx'/f'story{track:02}.bin'
    red=np.array([0,4,8,12,17,21,25,29],dtype='<u2')
    green=np.array([0,8,17,25,34,42,51,59],dtype='<u2')
    result={}
    for tick,palette,lines,tiles,_ in frames(path,False):
        cram=np.frombuffer(palette,'>u2').copy()
        shift=int(cram[0]) if track in (14,20) else 0
        cram[0]=0
        if cram[63]==0 and track not in (13,14,15,16,17,21):
            cram[63]=0xeee
        rgb=red[cram>>1&7]<<11 | green[cram>>5&7]<<5 | red[cram>>9&7]
        count=896 if track in (13,14,15,16,17,21) else 768
        data=np.frombuffer(b''.join(tiles[:count]),'u1')
        indices=np.stack((data>>4,data&15),axis=1).reshape(count,64)
        cells=rgb[indices+(lines[:count,None]<<4)]
        image=cells.reshape(-1,32,8,8).transpose(0,2,1,3).reshape(-1,256)
        if shift:
            image=np.roll(image,shift,axis=1)
        result[digest(image)]=tick
    return result


class ActPlayback:
    def __init__(self,*tracks):
        self.refs={t:reference(t) for t in tracks}
        self.seen={t:set() for t in tracks}
        self.peak=0

    def check(self,scene,n,video):
        t=scene-32
        if t not in self.refs:
            return
        w,h,pitch,fmt,raw=video
        assert fmt==2
        pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
        key=digest(pixels)
        if key in self.refs[t]:
            self.seen[t].add(key)
            self.peak=max(self.peak,np.count_nonzero(np.bincount(pixels.ravel())))
        elif self.seen[t] and np.any(pixels):
            raise AssertionError(('unexpected movie image',t,n,w,h))

    def finish(self):
        print('movies',[(k,len(self.seen[k]),len(r)) for k,r in self.refs.items()],'peak',self.peak)
        for t,r in self.refs.items():
            assert self.seen[t]==r.keys(),(t,sorted(r[k] for k in r.keys()-self.seen[t])[:20])
        assert self.peak<=61


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--rescue',action='store_true')
    args=parser.parse_args()
    refs={t:reference(t) for t in ([12] if args.rescue else range(6,12))}
    seen={t:set() for t in refs}
    errors=[]
    ram=None
    prev=None
    peak=0
    black=digest(np.zeros((192,256),'<u2'))
    def before(core,n):
        nonlocal ram
        if n==2300:
            ram=core.retro_get_memory_data(2)
    def after(n,video):
        nonlocal prev,peak
        if not ram or not video:
            return
        track=ct.c_uint8.from_address(ram+0xf501).value-7
        w,h,pitch,fmt,raw=video
        if track not in refs or w!=256:
            prev=None
            return
        assert fmt==2 and h==224
        pix=np.ndarray((224,256),'<u2',raw,strides=(pitch,2))
        peak=max(peak,np.count_nonzero(np.bincount(pix.ravel())))
        key=digest(pix[:192])
        if (track,key)==prev:
            return
        prev=track,key
        if key in refs[track]:
            seen[track].add(key)
        elif key!=black and seen[track]:
            if len(errors)<4:
                gx.write_png(args.output/f'bad-{track}-{n}.png',video)
            errors.append((track,n))
    events=['600:start:4','2325:start:4']
    if args.rescue:
        events+=['2230:left:4','2255:left:4','2280:left:4',*(pal_roof() if args.pal else ROOF_EVENTS)]
    sys.argv=['gx','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','12500' if args.rescue else '17300','--no-audio-file',
              '--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    print({t:(len(seen[t]),len(refs[t])) for t in refs},'mismatches',len(errors),errors[:8])
    print("missing ticks",[(t,r[k]) for t,r in refs.items() for k in r.keys()-seen[t]][:10])
    print("peak colors",peak)
    assert peak<=61
    assert not errors and all(len(seen[t])==len(refs[t]) for t in refs)


if __name__=='__main__':
    main()
