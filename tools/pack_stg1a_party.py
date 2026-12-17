"""Build party sprites and attack clips from the native 48 kHz observer runs."""
from pathlib import Path
import struct
import sys
import wave
import numpy as np
from scipy.signal import resample_poly
from pack_stg1a_rooftops import GFX, ROOT, rgb, pack_sprite, pce_color_to_md, decode_sprite

d = ROOT/'build/stg1a-rooftops-20261212'
def frame(folder,n):
 with (d/folder/'actors.raw').open('rb') as stream:
  stream.seek(n*75268+4)
  v=stream.read(65536)
  sat=[(x-32,y-64,t,h) for y,x,t,h in struct.iter_unpack('<4H',stream.read(512)) if 0<x<320 and 64<=y<300]
  pal=list(map(pce_color_to_md,struct.unpack('<512H',stream.read(1024))))
  r=stream.read(8192)
  return v,sat,pal,r
def parts(folder,n):
 v,s,p,r=frame(folder,n)
 cx,cy=struct.unpack_from('<HH',r,0x9e6)
 px,py=[(r[l]+256*r[l+25])//16 for l in [0x568,0x536]]
 return (px,py),[(x-px+cx//16,y-py+cy//16,t,h) for x,y,t,h in s if h%16==5 and y>32]

def spell_tiles(dest):
 # Compose the native palette-7 SAT pieces in display order.
 bank=bytearray()
 for folder,n in [('spell251',34)]+[('spell252',i) for i in (73,75,77,79)]:
  v,s,p,_=frame(folder,n)
  pieces=[item for item in s if item[3]&15==7][:3 if folder=='spell251' else 4]
  left=min(x for x,y,t,h in pieces)
  top=min(y for x,y,t,h in pieces)
  canvas=np.zeros((16,48) if len(pieces)==3 else (32,32),dtype=int)
  for x,y,t,h in pieces:
   pixels=np.array(decode_sprite(v,t,h&255,high_byte_first=True))
   if h&0x800: pixels=pixels[:,::-1]
   if h&0x8000: pixels=pixels[::-1,:]
   canvas[y-top:y-top+16,x-left:x-left+16]=pixels
  colors=rgb(p[368:384])
  nearest=((colors[:,None,:]-dest[3,1:,:])**2).sum(-1).argmin(1)+1
  nearest[0]=0
  bank.extend(pack_sprite(nearest[canvas].tolist()))
 assert len(bank)==2432
 (GFX/'stage1a_party_spells.bin').write_bytes(bank)

def build(poses_only=False):
 # Frame index, then up to 9 hardware pieces per pose.
 bank=bytearray(2*32*80)
 cache={}
 dest=rgb(np.fromfile(GFX/'stage1a_roof_pal.bin',dtype='>u2',offset=2).reshape(4,16))
 if not poses_only:
  spell_tiles(dest)
 for actor in (1,2):
  a='party23a'+str(actor)
  w='chwalk23' if actor==1 else 'walk232'
  seq=[(a,27)]+[(w,n) for n in ([5,13,20,27,36] if actor==1 else [25,33,1,3,12])]
  seq += [(a,38),(a,90),(a,127 if actor==1 else 100),(a,138 if actor==1 else 106),
          (w,80) if actor==1 else (a,145)]
  seq += [(a,n) for n in ([5,11,14,19,46,103,111,113,114] if actor==1 else [5,10,17,10,49,5,10,17,10])]
  if actor==2:
   seq[8]=('val23b',76)
   seq[9]=('val23b',88)
   seq[16:20]=[('air242',n) for n in (13,15,15,15)]
   seq += [(a,4),(a,6)]
  else:
   seq += [(a,27)]*2
  seq += [(f'slide24{actor}',n) for n in (4,8)]
  seq += [(f'spell24{actor}',n) for n in ([5,16] if actor==1 else [5,11,14,17,23,44,51,58])]
  if actor==1:
   seq += [('low271',16),('low271',17)]
  for index,(folder,n) in enumerate(seq):
   v,s,p,r=frame(folder,n)
   _,pieces=parts(folder,n)
   if index in (20,21): pieces=[(-8,-8,888+2*(index-20),0x86)]
   assert pieces
   # Remove the camera's one-frame lag, keeping the SAT offsets.
   bottom=max(y+len(decode_sprite(v,t,h)) for x,y,t,h in pieces)
   offset=((actor-1)*32+index)*80
   count=tiles=0
   for x,y,t,h in pieces:
    pixels=np.array(decode_sprite(v,t,h,high_byte_first=True))
    colors=rgb(p[256+(h&15)*16:272+(h&15)*16])
    lines=[3,2] if actor==2 else [3]
    diff=colors[:,None,None,:]-dest[None,lines,:,:]
    cost=(diff**2).sum(-1)
    cost[:,:,0]=999999
    # Keep skin, hair and clothing ramps distinct on the shared MD line.
    # Reserve line 2 for Valna's grey and green details. Leave projectiles
    # on their own nearest-colour mapping.
    if h&15==5:
     # Entries 16..31 use line 2. Keep the thin whip legible against
     # navy windows and give the folds of Valna's robe a blue midtone.
     if actor==1:
      whip = x<=-24 or x>=16
      mapping=np.array([0,4,8,3,4,5,15 if whip else 6,6 if whip else 7,
                        8,9,10,11,12,13,14,15])
     else:
      mapping=np.array([0,1,2,3,4,5,12,27,4,13,10,5,6,7,18,15])
    else:
     mapping=cost.reshape(16,-1).argmin(1)
    for j,line in enumerate(lines):
     z=np.where((pixels!=0)&(mapping[pixels]//16==j),mapping[pixels]%16,0)
     if not z.any():continue
     data=bytes(pack_sprite(z.tolist()))
     if data not in cache:
      cache[data]=len(bank)
      bank.extend(data)
     height,width=z.shape
     top=y if index in (20,21) else y-bottom-8
     struct.pack_into('>HbbBBBB',bank,offset+8+count*8,cache[data],x,top,width,height,line,0)
     count+=1
     tiles+=width*height//64
   assert 0<count<=9 and tiles<=144,(actor,index,count,tiles)
   bank[offset]=count
 # First two HUD rows in the native save previews. The active portrait
 # is uploaded independently of the pose's sprite tiles.
 import gzip
 assert len(bank)<=46720,len(bank)
 bank.extend(bytes(46720-len(bank)))
 if poses_only:
  path=GFX/'party.bin'
  portraits=path.read_bytes()[46720:]
  assert len(portraits)==384
  path.write_bytes(bank+portraits)
  return
 for i,left in enumerate((216,235,254)):
  data=gzip.decompress((d/f'hurt22a{i}/ending.mc0').read_bytes())
  assert struct.unpack_from('<II',data,24)==(288,232)
  pic=np.frombuffer(data,'u1',288*232*3,32).reshape(232,288,3)
  pixels=pic[16:32,left:left+16].astype(float)
  cost=((pixels[:,:,None,:]-dest[3]*18)**2).sum(-1)
  mapped=cost.argmin(2)
  for row in (0,8):
   for col in (0,8):
    bank.extend(pack_sprite(mapped[row:row+8,col:col+8].tolist()))
 assert len(bank)==47104,len(bank)
 bank.extend(bytes(47104-len(bank)))
 (GFX/'party.bin').write_bytes(bank)
 print(len(bank),'bytes')
 for i,name,start in [(0,'yuko',3.85),(1,'cham',14.85),(2,'valna',3.85)]:
  x=np.fromfile(d/f'party23a{i}/pcm.raw',dtype='<i2').reshape(-1,2).mean(1)
  j=round(start*48000/59.83)
  with wave.open(str(ROOT/'build/sfx'/f'{name}_attack.wav'),'wb') as out:
   out.setparams((1,2,44100,0,'NONE',''))
   out.writeframes(resample_poly(x[j:j+11000],147,160).astype('<i2').tobytes())

if __name__=='__main__':
 build(poses_only='--poses-only' in sys.argv)
