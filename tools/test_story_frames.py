"""Match each visible GX movie image against an independently decoded frame."""
import argparse
import ctypes as ct
import hashlib
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx
from verify_story_stream import frames
from test_story_subtitles import caption_top,subtitles
from stg1a_roof_route import ROOF_EVENTS, pal_roof


def digest(rgb):
    return hashlib.sha256(rgb.tobytes()).digest()


def reference(track,cues=None,composites=None):
    path=Path(__file__).resolve().parents[1]/'game/res/gfx'/f'story{track:02}.bin'
    red=np.array([0,4,8,12,17,21,25,29],dtype='<u2')
    green=np.array([0,8,17,25,34,42,51,59],dtype='<u2')
    result={}

    def check_band(start,stop,raster):
        # The window replaces the whole band, including blank columns.
        for (chapter,a),(b,_,rows) in cues.items():
            if chapter==track and start*544<(b+4)*3255 and stop*544>(a+4)*3255:
                band=raster[192+caption_top(track,rows):]
                # Chapter 6 fades through a solid color. Only these seven
                # full-height shots require covering a row of artwork.
                if track==6 and np.all(band==band[0,0]):
                    continue
                if a in {10:(4,),12:(2,15,30,172,199,225)}.get(track,()):
                    assert len(band)==8
                    continue
                assert not band.any(), ('caption over art',track,a,start)

    for tick,palette,lines,tiles,_ in frames(path,False):
        cram=np.frombuffer(palette,'>u2').copy()
        shift=int(cram[0]) if track in (14,20) else 0
        cram[0]=0
        if cram[63]==0 and track!=21:
            cram[63]=0xeee
        rgb=red[cram>>1&7]<<11 | green[cram>>5&7]<<5 | red[cram>>9&7]
        count=896 if track==21 or cues or composites is not None else 768
        data=np.frombuffer(b''.join(tiles[:count]),'u1')
        indices=np.stack((data>>4,data&15),axis=1).reshape(count,64)
        cells=rgb[indices+(lines[:count,None]<<4)]
        image=cells.reshape(-1,32,8,8).transpose(0,2,1,3).reshape(-1,256)
        if shift:
            image=np.roll(image,shift,axis=1)
        if composites is not None:
            # A presentation must be either the complete movie image or
            # that image with one whole subtitle window. Never accept
            # partial text, stale gutter tiles or a torn change of cues.
            full=composites.setdefault(digest(image[:192]),set())
            full.add(digest(image[192:]))
            for (chapter,_),(_,mask,rows) in cues.items():
                if chapter!=track:
                    continue
                top=caption_top(track,rows)
                band=image[192:].copy()
                band[top:]=np.where(mask[top:],rgb[63],0)
                full.add(digest(band))
        if cues:
            if result:
                check_band(previous_tick,tick,previous_image)
            previous_tick,previous_image=tick,image
            image=image[:192]
        result[digest(image)]=tick
    if cues:
        check_band(previous_tick,65535,previous_image)
    return result


class ActPlayback:
    def __init__(self,artifacts,*tracks):
        symbols=(artifacts/'build/midplayer.mmd.elf.sym').read_text().splitlines()
        self.timer=next(int(v[0],16)&65535 for l in symbols if len(v:=l.split())==3 and v[2]=='elapsed')
        self.cues={(t,a):(b,mask,lines) for t,a,b,mask,lines in subtitles() if t in tracks}
        self.captions=set()
        self.started=set()
        self.composites={t:{} for t in tracks}
        self.refs={t:reference(t,self.cues,self.composites[t]) for t in tracks}
        self.seen={t:set() for t in tracks}
        self.peak=0

    def check(self,scene,n,video,ram):
        t=scene-32
        if t not in self.refs:
            return
        w,h,pitch,fmt,raw=video
        assert fmt==2
        pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
        key=digest(pixels[:192])
        word=lambda addr:ct.c_uint16.from_address(ram+addr).value
        clock=(word(self.timer)*65536+word(self.timer+2))/3255-4
        if -4<=clock<0 and key in self.refs[t]:
            self.started.add(t)
        if t in self.started:
            for (track,a),(b,mask,lines) in self.cues.items():
                if track==t and abs(clock-(a+b)/2)<(b-a)/4:
                    top=caption_top(track,lines)
                    actual=pixels[192+top:]
                    assert np.array_equal((actual>>11)>=27,mask[top:]),(track,a,n,clock)
                    self.captions.add((t,a))
        if key in self.refs[t] and digest(pixels[192:]) in self.composites[t][key]:
            self.seen[t].add(key)
            self.peak=max(self.peak,np.count_nonzero(np.bincount(pixels.ravel())))
        elif self.seen[t] and np.any(pixels):
            raise AssertionError(('unexpected movie image',t,n,w,h))

    def finish(self):
        print('captions',len(self.captions))
        assert self.captions==self.cues.keys(),self.cues.keys()-self.captions
        print('movies',[(k,len(self.seen[k]),len(r)) for k,r in self.refs.items()],'peak',self.peak)
        for t,r in self.refs.items():
            assert self.seen[t]==r.keys(),(t,sorted(r[k] for k in r.keys()-self.seen[t])[:20])
        assert self.peak<=61


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--rescue',action='store_true')
    mode.add_argument('--skip-dense',action='store_true',help='Tap Start during track 9 decoding')
    args=parser.parse_args()
    cues={(t,a):(b,mask,lines) for t,a,b,mask,lines in subtitles()}
    composites={t:{} for t in ([12] if args.rescue else range(6,12))}
    refs={t:reference(t,cues,composites[t]) for t in composites}
    seen={t:set() for t in refs}
    errors=[]
    ram=None
    prev=None
    peak=0
    skip_frame=0
    city_frame=0
    if args.skip_dense:
        scheduled=gx.event_pressed
        def with_skip(events,frame,button):
            return (frame==skip_frame and frame>0 and button==gx.BUTTONS['start']) or scheduled(events,frame,button)
        gx.event_pressed=with_skip
    black=digest(np.zeros((192,256),'<u2'))
    def before(core,n):
        nonlocal ram
        if n==2300:
            ram=core.retro_get_memory_data(2)
    def after(n,video):
        nonlocal prev,peak,skip_frame,city_frame
        if not ram or not video:
            return
        track=ct.c_uint8.from_address(ram+0xf501).value-7
        if args.skip_dense:
            if track==9 and len(seen[9])>=15 and not skip_frame:
                skip_frame=n+1
            if track+7==2 and skip_frame and not city_frame:
                city_frame=n
        w,h,pitch,fmt,raw=video
        if track not in refs or w!=256:
            prev=None
            return
        assert fmt==2 and h==224
        pix=np.ndarray((224,256),'<u2',raw,strides=(pitch,2))
        peak=max(peak,np.count_nonzero(np.bincount(pix.ravel())))
        key=digest(pix[:192])
        band=digest(pix[192:])
        if (track,key,band)==prev:
            return
        prev=track,key,band
        if key in refs[track] and band in composites[track][key]:
            seen[track].add(key)
        elif (key!=black or np.any(pix[192:])) and seen[track]:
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
    if args.skip_dense:
        print('Start tap',skip_frame,'city',city_frame)
        assert skip_frame and 0<=city_frame-skip_frame<=12
        assert not errors and not seen[10]
        return
    print({t:(len(seen[t]),len(refs[t])) for t in refs},'mismatches',len(errors),errors[:8])
    print("missing ticks",[(t,r[k]) for t,r in refs.items() for k in r.keys()-seen[t]][:10])
    print("peak colors",peak)
    assert peak<=61
    assert not errors and all(len(seen[t])==len(refs[t]) for t in refs)


if __name__=='__main__':
    main()
