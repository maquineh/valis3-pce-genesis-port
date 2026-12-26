"""1:1 index crops, raw CRAM, no candidate colors injected."""

from poses import *

def center(im,x,y,t,size=16,c=white):

    ImageDraw.Draw(im).text((x,y),t,anchor='mt',font=font(size,True),fill=c)

def put(im,x,y,values,zoom=2,bg=None):

    art=pic(values)

    if bg:

        canvas=Image.new('RGB',art.size,bg)

        canvas.paste(art,mask=Image.fromarray((values>=0).astype('u1')*255))

        art=canvas

    im.paste(art.resize((art.width*zoom,art.height*zoom),Image.Resampling.NEAREST),(x-art.width*zoom//2,y-art.height*zoom//2))

def panel(title,sub,head):

    im=Image.new('RGB',(1192,1168),paper)

    label(im,24,20,'VALIS III      /      STAGE4B3      /      '+FINAL.upper()+'                                      GENESIS PLUS GX     ·     4 BPP + CRAM',15,cyan,True)

    label(im,24,55,title,32,white,True)

    label(im,24,104,sub,16,muted)

    for i,h in enumerate(head):center(im,307+194*i,151,h,16,cyan)

    return im

def row(im,i,f,n,tag):

    y=274+190*i

    rect(im,16,y-91,1160,182,'#162538' if i%2==0 else '#111f30')

    label(im,32,y-46,f'PCE   {f}',21,white,True)

    label(im,32,y-9,f'CD   {n}' if n else 'Banco de tiles',16,muted)

    label(im,32,y+22,tag,16,cyan,True)

    return y

im=panel('As cinco poses com a paleta normal','Cada coluna usa os índices e a CRAM do respectivo quadro. O Mega Drive está espelhado. Ampliação de 2×.',['Mega Drive USA','T270h','NTSC','PAL','Diferenças'])

forms=cdforms(FINAL,'NTSC')

sil=Image.new('RGB',(960,438),paper)

label(sil,24,20,'Contornos do guardião   /   1×',23,white,True)

for i,f in enumerate([75,79,80,76,77]):

    t,k=registered[f];n,idx=forms[t]

    md=colors(mdpose(k),cart(28,k),1)

    vals=[colors(shape(f,v,r),scene('desert',v,n,r),2) for r,v in [('t270h','NTSC'),(FINAL,'NTSC'),(FINAL,'PAL')]]

    old,nt,pal=vals

    assert np.array_equal(md,nt) and np.array_equal(md,pal)

    mask=old!=nt

    y=row(im,i,f,n,f'MD   {k}    ·    {mask.sum():,} â†’ 0'.replace(',','.'))

    for j,a in enumerate([md,*vals,np.where(mask,0xcea,-1)]):put(im,307+194*j,y,a)

    center(sil,104+i*188,66,'PCE '+str(f),16,cyan)

    for j,col in enumerate(['#f2ebd4','#151c2e']):

        rect(sil,16+i*188,104+j*154,176,142,col)

        for o,a in enumerate([md,nt]):put(sil,61+86*o+i*188,174+j*154,a,1,col)

label(sil,24,413,'Mega Drive espelhado à esquerda e Mega CD à direita em cada par.',14,muted)

sil.save(ROOT/'silhouettes.png')

label(im,24,1140,'A última coluna marca qualquer diferença desde a T270h. As duas versões novas coincidem com a referência nos 13.992 pixels opacos.',15,muted)

im.save(ROOT/'body.png')

im=panel('As poses exclusivas do PC Engine','A pose 83 não apareceu nas rotas. A composição usa o descritor do banco e a linha de cor da pose 78.',['T270h','NTSC','PAL','Fundo claro','Fundo escuro'])

for i,f in enumerate([78,81,82,83,84]):

    n=forms[descriptors(f,asset('phase4b2'))[0][5]][0] if f!=83 else None

    y=row(im,i,f,n,'0 diferenças')

    vals=[colors(shape(f,v,r),scene('desert',v,n or 10397,r),2) for r,v in [('t270h','NTSC'),(FINAL,'NTSC'),(FINAL,'PAL')]]

    for j,a in enumerate(vals+vals[1:]):

        assert np.array_equal(a,vals[0])

        put(im,307+194*j,y,a,2,[None,None,None,'#f2ebd4','#070d18'][j])

im.save(ROOT/'exclusive.png')

