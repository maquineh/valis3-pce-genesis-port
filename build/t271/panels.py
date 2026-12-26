from freeze import *
from PIL import Image
for v in REGIONS:
 canvas=Image.new('RGB',(1152,1572),paper)
 label(canvas,23,22,'VALIS III   /   STAGE4B3     ·     '+v+'     /     GENESIS PLUS GX',16,cyan,True)
 label(canvas,22,57,'Último quadro congelado',31,white,True)
 for i,title in enumerate(['T270h','T271','Detalhe das duas versões','Diferenças']):
    label(canvas,24+280*i,118,title,17,cyan,True)
 for i,(k,f) in enumerate(ALL.items()):
    a,b=[im(path(v,k,r),f-1) for r in (PREV,FINAL)]
    mask=(a!=b).any(2)
    y=155+i*278
    label(canvas,24,y,f'{NAMES[k]}     /     {f-1}     ·     {mask.sum()} pixels',17,white,True)
    assert not mask.any()
    u,w=np.where((sprites(get(path(v,k,FINAL),f-1))>=0)&(np.indices(mask.shape)[0]>=95))
    x0,y0=min(224,max(0,int(w[0])-16)),min(168,max(0,int(u[0])-20))
    for j,m in enumerate([a,b]):
        pic=Image.fromarray(m)
        canvas.paste(pic,(24+j*280,y+31))
        part=pic.crop((x0,y0,x0+32,y0+56))
        canvas.paste(part.resize((128,224),Image.Resampling.NEAREST),(584+j*132,y+31))
    delta=(a//4).copy()
    delta[mask]=[116,255,210]
    canvas.paste(Image.fromarray(delta),(864,y+31))
 label(canvas,24,1540,'Quadros completos a 1×. O detalhe de 4× mostra a mesma posição. Em verde, todas as diferenças de RGB.',15,muted)
 canvas.save(ROOT/f'freeze-{v}.png')
canvas=Image.new('RGB',(1152,1820),paper)
label(canvas,24,22,'VALIS III   /   STAGE4B3     ·     T271     /     CONTROLE DESDE A INICIALIZAÇÃO',16,cyan,True)
label(canvas,22,57,'Da invocação ao retorno de Yuko',31,white,True)
for j,title in enumerate(['Último quadro','24 HP','Sala','Yuko e HUD']):label(canvas,24+280*j,116,title,17,cyan,True)
for i,(v,k) in enumerate((v,k) for k in RISE for v in REGIONS):
 y=154+i*276
 f=RISE[k]
 label(canvas,24,y,f'{v}    /    {NAMES[k]}    ·    {f-1} a {f+2}',17,white,True)
 for j in range(4):canvas.paste(Image.open(path(v,k,FINAL)/f'{f+j-1}.png'),(24+280*j,y+31))
canvas.save(ROOT/'return.png')

