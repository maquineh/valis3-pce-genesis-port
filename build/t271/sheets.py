"""Unscaled GX captures plus separate diagnostic sheets made from VDP data."""

from compare import *

from PIL import Image

def header(title,subtitle,width,height):

    im=Image.new('RGB',(width,height),paper)

    label(im,24,20,'VALIS III     /     STG4B     /     T271                                     GENESIS PLUS GX',14,cyan,True)

    label(im,24,49,title,28,white,True)

    label(im,24,95,subtitle,16,muted)

    return im

def center(im,x,y,value,n=15,c=white):

    ImageDraw.Draw(im).text((x,y),value,font=font(n,True),anchor='mt',fill=c)

def full(name,title,subtitle,columns,moments,note):

    w=len(columns)*278+26

    im=header(title,subtitle,w,222+len(moments)*266)

    for j,(col,d) in enumerate(columns):

        x=24+278*j

        center(im,x+128,139,col,17,cyan)

        r=trace(d)

        for idx,(caption,md,cd) in enumerate(moments):

            n=md if d.name=='28' else cd

            y=174+idx*266

            frame=Image.open(d/f'{n}.png')

            assert frame.height==224

            im.paste(frame,(x+128-frame.width//2,y))

            center(im,x+128,y+231,f"{caption}   ·   {n}   ·   {r[n]['colors']} cores",14,muted)

    label(im,24,im.height-33,note,15,cyan,True)

    im.save(ROOT/name)

full('damage.png','Dano do guardião em seis quadros','Cada coluna segue o próprio relógio. O quadro zero é o primeiro em que o HP já caiu. Capturas em escala 1×.',

     [('Mega Drive  ·  USA',ROOT/'MD/28'),('T270h  ·  NTSC',read('desert','NTSC','t270h')),('T271  ·  NTSC',read('desert','NTSC')),('T271  ·  PAL',read('desert','PAL'))],

     [('Antes',1027,10911),('Início  +2',1030,10914),('Fim  +7',1035,10919),('Normal  +8',1036,10920)],

     'No T271, o guardião continua visível. A cor normal volta no quadro +8, enquanto a invulnerabilidade segue a lógica do port.')

def trio(k):

    return [(f'{title}  ·  {v}',read(k,v,r)) for v in REGIONS for r,title in [('t270h','T270h'),(FINAL,'T271')]]

full('gameplay.png','Paleta normal em jogo','Quadros completos gravados no GX. Cada par compara a mesma região e o mesmo instante.',

    trio('desert'),[('Tiro baixo',0,10464),('Pose exclusiva',0,10594),('Subida e anel',0,10800),('Dano',0,10914)],

    'A linha 2 mantém as cores das cinco poses registradas. A pose exclusiva e o dano continuam iguais à T270h.')

full('attacks.png','Tiros baixo e alto','Golpes adicionais por controle. A base do tiro baixo conserva as três cores do PC Engine.',

    trio('ring'),[('Tiro baixo',0,10483),('Tiro alto',0,10625),('Após o efeito',0,10626)],

    'A última linha mostra o corpo já na paleta normal, ainda dentro da janela de invulnerabilidade.')

full('retry.png','Morte durante a recuperação do guardião','No teste com o tiro alto, Yuko perde o último ponto de vida no quadro 10627.',

    trio('ring'),[('Congelamento',0,10672),('Retorno',0,10673),('Início da sala',0,10674),('Sala reiniciada',0,10675)],

    'A lista antiga termina no retorno. Em 10674 ficam apenas os planos da sala. Yuko e os três corações aparecem em 10675.')

full('life.png','Morte sem revidar','Yuko morre em 10495. A recarga reaproveita parte dos tiles do guardião a partir de 10541.',

    trio('life'),[('Congelamento',0,10540),('Retorno',0,10541),('Início da sala',0,10542),('Sala reiniciada',0,10543)],

    'A T271 encerra a lista antiga antes que os tiles reutilizados apareçam. A primeira imagem de Yuko é idêntica à da T270h.')

im=header('Anéis e invocações','Cores lidas da CRAM e pixels da VRAM. As ampliações usam múltiplos inteiros. O azul de fundo indica transparência.',1050,670)

for j,(caption,d) in enumerate([('MD  ·  normal',None),('CD  ·  normal',10911),('MD  ·  dano',None),('CD  ·  dano',10914)]):

    y=183+j*115

    label(im,22,y+38,caption,17,cyan if d else white,True)

    for i,(kind,s,t,x,_) in enumerate(reference()):

        cx=242+137*i

        if not j:center(im,cx,139,f'{kind}  {i+1 if i<4 else i-3}',15,muted)

        if d:

            b=scene('desert','NTSC',d)

            a=colors((quarter if t>=1400 else tile)(b,t),b,2)

        else:a=colors(x,cart(28,1032 if j==2 else 1024),1)

        frame=pic(a)

        size=3*frame.width

        im.paste(frame.resize((size,size),Image.Resampling.NEAREST),(cx-size//2,y+48-size//2))

label(im,24,635,'2.243 pixels opacos por paleta e região. Nenhuma divergência nos quatro anéis e nas duas invocações.',16,cyan,True)

im.save(ROOT/'tiles.png')

im=header('Limites da imagem','Recortes de 64 × 16 pixels ampliados 4×. A linha horizontal marcada na margem contém o último ou o primeiro pixel de céu.',950,542)

for i,(v,k,n,x,y) in enumerate([('NTSC','desert',11550,187,34),('PAL','life',10541,34,39),('PAL','ring',10673,34,39)]):

    top=188+115*i

    label(im,20,top+8,v,16,cyan,True)

    label(im,20,top+34,f'q. {n}',14,muted)

    for j,(r,col) in enumerate([('t263b','T263b'),('t270h','T270h'),(FINAL,'T271')]):

        left=118+275*j

        if not i:center(im,left+128,144,col,18)

        frame=Image.open(read(k,v,r)/f'{n}.png').crop((x-32,y-8,x+32,y+8))

        im.paste(frame.resize((256,64),Image.Resampling.NEAREST),(left,top))

        rect(im,left-8,top+32,7,4,amber)

        center(im,left+128,top+73,f'x = {x}    y = {y}',14,muted)

label(im,20,514,'Zero diferenças nas três linhas. A comparação dos quadros completos está em timing.csv.',15,cyan,True)

im.save(ROOT/'edges.png')

