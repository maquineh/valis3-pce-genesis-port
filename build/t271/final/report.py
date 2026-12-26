"""Offline report. All frame selections point to full, unmodified GX samples."""
from proof import *
from html import escape
from string import Template
def link(path,name):return f'<a href="final/{path}">{escape(name)}</a>'
def filelinks(items):
    return '<div class="files">'+''.join(link(path,name) for path,name in items)+'</div>'
def figure(file,alt,sub):
    return f'<figure><a href="final/{file}.png"><img src="final/{file}.png" width="1136" alt="{escape(alt)}"></a><figcaption>{sub}</figcaption></figure>'
def body():
    assert 'PASS' in (OUT/'seal-2.log').read_text()
    choices={'life-life':'Sem revidar','ring-ring':'Tiro alto','10787-10787':'Dois topos 460','10789-10789':'Topo 468, voo e anel','red-red':'Invocação sob dano','ice-ice':'Gelo e nova tentativa','ice-red':'Gelo e espada','10789-10787':'468 → dois topos 460','life-10789':'Sem revidar → 468'}
    rows=[];selections=[];frames={}
    for k,label0 in choices.items():
        t=readmeta('NTSC',k)
        assert t['returns']==readmeta('PAL',k)['returns']
        l,l2=t['locks'];a,b=t['deaths'];u,w=t['returns'];e,e2=t['firstenemy']
        cells=(a,u,l2,b,w,w+1,w+2,e2)
        rows.append('<tr><th scope="row">'+label0+'</th>'+''.join(f'<td>{f}</td>' for f in cells)+'</tr>')
        selections.append(f'<option value="{k}"'+(' selected' if k=='ring-ring' else '')+'>'+label0+'</option>')
        frames[k]=[a,u,u+2,e,l2,l2+15,l2+16,b,b+45,w,w+1,w+2,e2,w+390]
        for n in frames[k]:
            for v in REGIONS:assert capturepath(v,k,n).is_file(),(v,k,n)
    steps=['Primeira morte','Recarga 1','Yuko de volta','Primeiro inimigo','Nova arena','Fim da carga','Guardião visível','Segunda morte','Último congelado','Recarga 2','Sala restaurada','Yuko e HUD','Inimigo de volta','Final da captura']
    steps=''.join(f'<option value="{i}"'+(' selected' if i==9 else '')+'>'+s+'</option>' for i,s in enumerate(steps))
    galleries=[('body','Cinco poses MD'),('exclusive','Exclusivas do PCE'),('damage','Paleta de dano'),('attacks','Ataques e bases'),('gameplay','Luta'),('return','Cinco retornos'),('freeze-NTSC','Morte em NTSC'),('freeze-PAL','Morte em PAL'),('seams','Rolagem'),('edges','Bordas')]
    hashes={r['region']:r['sha256'] for r in table(OUT/'disc.csv') if r['version']==FINAL and r['file']=='valis3.iso'}
    native=''.join(f'<div><h3>{v}</h3><a id="a{v}" href="final/frames/t271f-{v}/ring-ring/gx-12019.png"><img id="i{v}" width="512" height="448" src="final/frames/t271f-{v}/ring-ring/gx-12019.png" alt="Recarga 2 em {v}"></a></div>' for v in REGIONS)
    csvs=sorted((p.name,p.stem) for p in OUT.glob('*.csv'))
    return Template((OUT/'layout.html').read_text(encoding='utf8')).substitute(
      rows=''.join(rows),options=''.join(selections),steps=steps,frames=json.dumps(frames),native=native,
      hero=figure('pal-12019','T270h e T271f no mesmo quadro PAL','O recorte inferior amplia os pixels sem suavização. A posição da borda e todos os demais pixels permaneceram iguais.'),
      run=figure('duas-mortes','As duas mortes e o segundo retorno','Na segunda entrada da rota de tiro alto, o guardião reaparece no quadro 11374. O retorno seguinte termina com três corações de Yuko em 12021.'),
      ice=figure('gelo','Gelo na primeira tentativa e espada na segunda','A mesma invocação atinge Yuko em x160, com idade 2. A linha 2 volta ao normal em 10902 e 12151.'),
      fixes=filelinks([('changes.csv','13 coordenadas e cores'),('delta-12019.png','Diferença em 1×'),('before.png','T270h em 1×'),('frames/t271f-PAL/ring-ring/gx-12019.png','T271f em 1×')]),
      tests=filelinks([('confirmed/results.txt','18 verificações'),('routes.csv','12 rotas da campanha'),('coverage.csv','Cobertura por partida'),('afterlife.csv','7.038 quadros após a morte'),('sha256.csv','Hashes dos quadros'),('captures.csv','Hashes das capturas'),('seal-2.log','Conferência final')]),
      registers=filelinks([('addresses.csv','Endereços'),('repeat-dma.csv','DMA das 36 entradas'),('banks.csv','Paletas, idades e HUD'),('reloads.csv','Transições'),('memory-detail.csv','Pilha e Z80'),('vdp-entry.csv','VDP na entrada'),('iso-dates.csv','Datas do disco')]),
      proof=filelinks([(k+'.png',label) for k,label in galleries]),csvs=filelinks(csvs),
      ntsc=hashes['NTSC'],pal=hashes['PAL'])
if __name__=='__main__':
    (ROOT/'index.html').write_text(body(),encoding='utf8')

