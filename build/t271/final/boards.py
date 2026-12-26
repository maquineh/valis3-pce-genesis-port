"""Pixel-exact sheets from emulator captures. Only integer nearest-neighbour scaling."""
from proof import *
import numpy as np
ink='#f4f7ff';aqua='#61e1c4';sand='#ffbf72';dusk='#111d30';dim='#adc2d8';bg='#091323'
def put(im,x,y,s,size=17,color=ink,bold=False):
    f=font(size,bold)
    w=f.getlength(s)
    assert x+w<=im.width,(s,x+w,im.width)
    ImageDraw.Draw(im).text((x,y),s,font=f,fill=color,anchor='lt')
def frame(c,im,x,y,scale=1):
    if scale>1:im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
    c.paste(im,(x,y))
def heading(c,number,title,sub):
    put(c,32,26,'VALIS III    /    STAGE4B3    /    T271f',14,aqua,True)
    put(c,c.width-92,26,number+'   /   03',14,dim,True)
    put(c,32,57,title,32,ink,True)
    put(c,32,104,sub,18,dim)
def hero():
    k='ring-ring';n=12019
    c=Image.new('RGB',(1120,944),bg)
    heading(c,'01','Segunda recarga no PAL','Quadro 12019   ·   46 quadros após a segunda morte   ·   A imagem volta em y39, x34 nas duas versões.')
    a,b=[img('PAL',k,n,r) for r in ('t270h',FINAL)]
    d=(np.array(a)!=np.array(b)).any(2)
    assert bounds(d)==(13,151,165,40,40)
    for j,im in enumerate((a,b)):
        x=32+j*544
        rect(c,x,147,512,49,dusk)
        put(c,x+14,161,['T270h    /    13 pixels da invocação','T271f    /    Céu restaurado'][j],20,[sand,aqua][j],True)
        frame(c,im,x,196,2)
        put(c,x,667,('23 cores' if not j else '16 cores')+'    ·    x144–175, y36–45 ampliados 16×',17,dim,True)
        frame(c,im.crop((144,36,176,46)),x,703,16)
    put(c,32,892,'Linha 40',18,aqua,True)
    put(c,131,892,'A invocação ocupava x151–165. Os 13 pixels opacos agora coincidem com o fundo.',18,ink)
    c.save(OUT/'pal-12019.png')
    diff=np.zeros((224,256,3),dtype='u1');diff[d]=[255,191,114]
    Image.fromarray(diff).save(OUT/'delta-12019.png')
def matrix(num,title,sub,rows,foot,file):
    h=149+len(rows)*325+56
    c=Image.new('RGB',(1136,h),bg)
    heading(c,num,title,sub)
    for i,(v,k,legend,items) in enumerate(rows):
        y=147+i*325
        rect(c,32,y,1072,41,dusk)
        put(c,45,y+10,v,18,aqua,True)
        put(c,114,y+10,legend,18,ink,True)
        for j,(n,desc) in enumerate(items):
            x=32+j*272
            frame(c,img(v,k,n),x,y+41)
            put(c,x,y+279,str(n),16,sand,True)
            assert font(16,False).getlength(desc)<199,desc
            put(c,x+55,y+279,desc,16,ink)
    put(c,32,h-47,foot,17,dim)
    c.save(OUT/file)
def journey():
    k='ring-ring'
    rows=[('NTSC',k,'Do primeiro combate à volta do guardião',[(10627,'Primeira morte'),(10675,'Yuko com 24 HP'),(11358,'Nova carga, etapa 1'),(11374,'Guardião com 120 HP')])]
    for v in REGIONS: rows.append((v,k,'Segunda morte em 11973    /    A campanha passa de duas vidas para uma',[(12018,'Último congelado'),(12019,'24 HP, 1 vida'),(12020,'Sala sem sprites'),(12021,'Yuko e três corações')]))
    matrix('02','Duas mortes na mesma partida','Rota do tiro alto   ·   Controles desde o boot   ·   Genesis Plus GX   ·   Capturas integrais de 256 × 224 pixels.',rows,
           'A SAT fica com uma entrada invisível em +46 e +47. O primeiro inimigo do deserto volta em 12166 nos dois modos.','duas-mortes.png')
def freeze_panel():
    k='ice-red'
    rows=[('NTSC',k,'Primeira tentativa    /    Gelo ativo, 6 de dano ao guardião',[(10894,'Golpe com gelo'),(10896,'Paleta de dano'),(10897,'Morte na subida'),(10902,'Cor normal')]),
          ('NTSC',k,'Segunda tentativa    /    Espada sem gelo, 4 de dano ao guardião',[(12143,'Golpe sem gelo'),(12145,'Paleta de dano'),(12146,'Morte na subida'),(12151,'Cor normal')]),
          ('PAL',k,'Segunda tentativa    /    Carga da arena e retorno ao deserto',[(11643,'Guardião visível'),(12146,'Morte na subida'),(12194,'Yuko e HUD'),(12339,'Primeiro inimigo')])]
    matrix('03','A invocação atinge Yuko na subida','As duas mortes acontecem no passo 504 do guardião, com a invocação de idade 2 em x160 e a paleta de dano ativa.',rows,
           'A espada reutiliza o espaço do ataque anterior. O efeito de gelo está inativo durante toda a segunda luta.','gelo.png')
if __name__=='__main__':
    hero();journey();freeze_panel()
    print('OK')

