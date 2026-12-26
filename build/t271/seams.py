"""Native GX crops, static references and exact differences, 2 routes x 2 regions."""
from reference import *
width=1176
im=Image.new('RGB',(width,1300),paper)
label(im,28,24,'VALIS III    /    STG4B     ·     T271                                            GENESIS PLUS GX     /     256 × 224',15,cyan,True)
label(im,28,60,'Retorno ao deserto após a perda de vida',31,white,True)
label(im,28,109,'Cada recorte começa em x0. A última coluna realça em verde os pixels que mudaram. Ampliação por vizinho mais próximo.',16,muted)
for i,title in enumerate(['T267b','T271','Plano de referência','Mudança desde a T267b']):
    label(im,28+285*i,162,title,18,white,True)
y=207
for v,box,factor in [('NTSC',(0,84,44,112),6),('PAL',(0,188,44,224),6)]:
    for k,start in RETRY.items():
        n=start+(v=='NTSC')
        fixed,a,mask=target(v,k,n)
        b=pixels(read(k,v)/f'{n}.png')
        assert np.array_equal(b,fixed) and np.array_equal(mask,(a!=b).any(2))
        count,x0,x1,y0,y1=bounds(mask)
        title='Sem revidar' if k=='life' else 'Tiro alto'
        label(im,28,y,f'{v}    ·    {title}    ·    quadro {n}',17,cyan,True)
        label(im,446,y,f'x{x0}–{x1}   y{y0}–{y1}    ·    {factor}×',16,muted)
        label(im,884,y,f'{count} → 0 pixels divergentes',17,cyan,True)
        delta=b.copy()
        delta[mask]=[115,255,233]
        for j,frame in enumerate([a,b,fixed,delta]):
            pic0=Image.fromarray(frame).crop(box)
            im.paste(pic0.resize((factor*pic0.width,factor*pic0.height),Image.Resampling.NEAREST),(28+285*j,y+32))
        y+=factor*pic0.height+58
label(im,28,y+1,'NTSC usa o início estável da sala. PAL usa a arena do quadro anterior com a mesma borda de vídeo. Cada teste compara os 57.344 pixels.',15,muted)
im=im.crop((0,0,width,y+46))
im.save(ROOT/'seams.png')
