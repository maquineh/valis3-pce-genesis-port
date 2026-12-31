# Checkpoint do port — 1 de dezembro de 2026

## Versão para jogar

`main` no commit `a2b4dd8` contém o chefe da STG2C validado no Genesis Plus GX.
No disco local `dist/valis3_mcd.cue`, uma esquerda a partir de CITY seleciona
o confronto. A imagem `dist/valis3_mcd.iso` tem SHA-256
`13b542840753dc35813f1cbc7c63226140ad215324df16c74726cbc7d8657744`.

- [Chefe e chama](../build/craft-stage2-frames/boss-final.log): 1.319/1.319 e
  203/203 pixels opacos da referência, respectivamente, com tolerância de 20
  por canal RGB. O medidor começou cheio e os 16 pontos de dano abriram STAGE3A.
- [Rota completa](../build/craft-stage2-frames/route-default.log): seis
  transições pelo controle; o save passou na verificação de CRC.
- [Verificação do disco](../build/craft-stage2-frames/verify-final.log):
  140 verificações, zero falhas. [Relatório e IDs da comparação](../build/craft-stage2-boss.cany/report.md).

## Frames das outras fases — trabalho em andamento

Branch: `checkpoint/2026-12-01-frames`. O [painel das 15 capturas distintas](../build/craft-stage-frames/estado-das-capturas.png)
e as [poses por personagem](../build/craft-stage-frames/player-research/poses-por-personagem.png)
distinguem saves do mesmo cenário que têm personagens ou quadros diferentes.

| Cena | O que foi observado no PC Engine | O que está no protótipo Mega CD |
|---|---|---|
| Santuário, STG1A | A prévia do save está preta. Na reprodução, cenário e HUD aparecem no quadro 3 e a personagem de uniforme rosa no 4 (contagem a partir de zero). As duas execuções coincidiram nos primeiros 215 quadros. [Fade](../build/craft-stage-frames/original-run/shrine-fade.png) · [salto e deslocamento](../build/craft-stage-frames/original-run/shrine-input.png) | Em `STAGE1A.MMD`, repouso e duas passadas no lugar do marcador. Os três desenhos coincidem com os descritores locais `$AF18/$AF33/$AF3E`. O save não sustenta atribuir uma espada a essa personagem. |
| Castelo de gelo, STG3A | Os dois inimigos verdes exibem o quadro `$31` da animação `$1C`, com seis poses de `$2F` a `$34`. `$FF` mantém a última. [Folha indexada](../build/craft-stage-frames/ice-research/stg3a-green-1c.png) · [movimento original](../build/craft-stage-frames/original-run/ice-motion.png) | Em `STAGE3A.MMD`, repouso, duas passadas, espada e patrulhas montadas com a arte do save. O reinício da animação na patrulha é uma adaptação. Nos dois mapas, **98.304/98.304 pixels** da nova paleta conferem com a BAT do PCE; antes, 3.280 pixels azuis saíam transparentes. |
| Cemitério, STG4A | O `.mc9` contém arte própria de repouso e caminhada; há também [quadros do clarão no cenário](../build/craft-stage-frames/original-run/graveyard-flash.png). | `STAGE4AX.MMD` (exploração em duas telas) usa as três poses do save. `STAGE4A.MMD` é a outra versão do cemitério, com combate, e não foi alterada nesta etapa. |

O [empacotador](../tools/pack_stage_actor_frames.py) gerou os recursos e a
compilação nativa criou `build/valis3.iso` (SHA-256
`11b462504832337ce17d56632ebfbe7b59e180f3b6491b6d9b04bfcd46933f54`).
Essa é a **ISO experimental**. Ela não substituiu o disco em `dist/`.

## De onde retomar

1. Preparar um CUE separado com `tools/mcd_make_disc.py` para essa ISO e usar
   o mesmo Genesis Plus GX e BIOS US do disco validado. O [primeiro ensaio](../build/craft-stage-frames/probe/STG1A.log)
   usou um CUE temporário de caminhos absolutos: o core reportou **49,701 fps**,
   e a RAM no quadro 2550 indicou **cena 0**, em vez da **11** do santuário.
   O teste parou nessa asserção, antes de comparar sprites. O disco validado
   reportava 59,923 fps. A causa da diferença ainda não está estabelecida.
2. Executar `tools/test_stage_actor_frames.py` contra o CUE novo e observar a
   caminhada nas duas direções, a espada do castelo e as seis poses da patrulha.
   A implementação ainda usa a espada abaixada durante o deslize; a [pesquisa de poses](../build/craft-stage-frames/player-research/agachar-e-deslizar.png)
   identifica a sequência original `$8787 → $878D → $8793` para o personagem
   desse save do castelo.
3. Alinhar o teste de reprodução da paleta e `docs/palette-sharing.md` à receita
   usada nesta compilação, repetir o teste da rota e `tools/verify_all.py`.
   A receita do castelo é:

   ```text
   py -3 tools/pack_state_window.py states/stg3a_additional.mc4 stage3a_state 32 32 --columns 0,32 --palette-order 0,1,2,2 --reserve-line3 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --pack-all-palettes
   py -3 tools/pack_stage_actor_frames.py
   ```

## Retomada concluída — 2 de dezembro de 2026

A montagem de CUE por `tools/mcd_make_disc.py` foi usada para repetir a captura
com Genesis Plus GX e a BIOS US. O core reportou **59,923 fps**; STG1A carregou
a cena esperada e o teste de quadros passou. O resultado anterior de 49,701 fps
com um CUE temporário de caminhos absolutos não se repetiu com o CUE montado
pelo script oficial.

- `tools/test_stage_actor_frames.py`: **PASS** em STG1A, STG3A e STG4A; as seis
  poses de patrulha da STG3A também passaram. Capturas e logs estão em
  `build/resume-stage-frames-20261202/actor-frames-test/`.
- `tools/test_stage_palette.py`: **5 testes aprovados**; `tools/test_stage2c_palette.py`:
  **1 teste aprovado**. O teste de reprodução e `docs/palette-sharing.md` agora
  usam a ordem `0,1,2,2` e reservam os índices `1..15` da linha 3 para STG3A.
- `tools/test_stage_combat_integration.py --mode progress`: **PASS** em 10.000
  quadros, com a sequência `[3, 7, 4, 6, 20, 5, 3]`, seis transições e CRC válido
  no BRAM. A sequência e os eventos estão em
  `build/resume-stage-frames-20261202/route-progress/`.
- `tools/verify_all.py`: **140 PASS, 0 FAIL** após atualizar a distribuição.

A ISO testada foi promovida para `dist/valis3_mcd.iso`; o SHA-256 de
`build/valis3.iso` e `dist/valis3_mcd.iso` é
`11b462504832337ce17d56632ebfbe7b59e180f3b6491b6d9b04bfcd46933f54`.
Os 54 WAVs da trilha sonora foram reutilizados porque os hashes conferiam.

O próximo chat deve começar verificando a branch `checkpoint/2026-12-01-frames`
e o working tree, depois consultar `docs/stage-status.md` para escolher a próxima
frente ainda incompleta. Não é necessário repetir as verificações acima se os
recursos correspondentes não mudarem.

## Retomada — 3 de dezembro de 2026

A branch solicitada, `checkpoint/2026-12-01-frames`, já era a branch ativa; o
working tree existente foi preservado. A revisão de `docs/stage-status.md`
separou o CITY de `STAGE1.MMD` (derivado do Genesis) da primeira fase do PCE,
`STG1A`, e registrou o alvo solicitado de 320×240 PAL/50 Hz.

- `docs/hardware-limits.md` agora registra H40/V30 PAL, 64 entradas CRAM em
  quatro linhas compartilhadas, limites do VDP e a divisão de trabalho entre
  os dois 68000. O jogo ainda está configurado para US/NTSC H32; o modo 320×240
  ainda não foi integrado.
- `tools/pack_state_window.py` ganhou `--width`, `--height` e `--out-dir`, com
  os padrões antigos preservados. O recorte BAT `STG1A` 40×30 tem 1.200 células
  e 188 variantes de tile/paleta; a prévia está em
  `build/stg1a-review-20261203/packed-320x240/`.
- O save tem arte útil no BAT, mas seu viewport salvo em `(0,244)` é preto.
  O replay shim não leu controles nem setores; o replay pelo BIOS real alterou
  a BAT inteira e terminou em listras azuis após nove VBlank IRQs. Nenhum dos
  replays serve como captura de gameplay.
- A pasta `H:\mednafen-1.32.1-win64\mcs` não contém save STG1A: seus quatro
  slots são STG2A (dois), STG2C e STG4A; `mcs+` não tem arquivos de estado.
  Quatro poses do PCE foram
  comparadas aos quadros do Mega CD (2550, 2605, 2612 e 2665); nenhuma amostra
  excedeu 20 níveis RGB de erro e o máximo observado foi 17. Isso valida os
  recortes dos atores, não a sequência completa nem os diálogos, HUD e salto.
- A comparação lado a lado de frame 45 do PCE com frame 2550 do Mega CD está em
  `build/stg1a-review-20261203/frame45-pce_vs_2550-megacd.png`. Ela não é uma
  reprodução temporal sincronizada. Para comparar todo o jogo com os mesmos
  comandos, falta o CUE/ISO PCE ou um filme Mednafen; as capturas existentes
  são contact sheets.

Retomar recuperando o loader/câmera e as quatro áreas de `STG1A`; validar
colisões, inimigos, ataques, saídas e temporização PAL contra o PCE japonês de
60 Hz. Só então integrar o módulo completo e avançar pelos outros blocos PCE.

## Comparação amostra por amostra — build H32 anterior — 3 de dezembro de 2026

Como a pasta Mednafen não tinha um save adicional de `STG1A`, usei os 20 quadros
selecionados do contact sheet PCE (frames 40–480) e comparei cada pose visível
com capturas novas do módulo Mega CD. O resultado e as imagens estão em
[`frame-by-frame/README.md`](../build/stg1a-review-20261203/frame-by-frame/README.md).

- A varredura localizou três poses distintas: repouso `$8636/$AF18`, passada
  `$8667/$AF49` e salto `$AF6F`. Os samples mostram a personagem em x=16, salto
  no frame 125, caminhada para a direita no 225 e repouso em x=46 a partir do
  frame 250.
- `tools/pack_stage_actor_frames.py` agora usa esses descritores na `STG1A`.
  O módulo carrega duas janelas BAT 32×28 (linhas 0 e 8), com 189 tiles, nasce
  em `(24,183)` e usa scroll vertical de 9 pixels. O salto fixo usa impulso
  `-56` em unidades de 1/16 de pixel; é aproximação visual, não a física original.
- Comparei PCE frames 100, 125, 225 e 250 com Mega CD frames 2550, 2412, 2603 e
  2710, com os atores na mesma coordenada da tela. Os quatro recortes têm 100%
  dos pixels opacos dentro de 20 níveis RGB; erro máximo 14. Nos três samples
  sem diálogo, 94,6% dos pixels de fundo comparados ficam dentro de 20 níveis,
  com erro médio de canal perto de 5,3.
- `tools/build_megacd.ps1` compilou a ISO experimental US/NTSC H32. O teste
  Genesis Plus GX em `build/stg1a-review-20261203/actor-frames-test-9/` passou
  para `STG1A`, `STG3A` e `STG4A`, incluindo os seis quadros da patrulha de
  `STG3A`.

Ainda são snapshots selecionados, não reprodução sincronizada quadro a quadro:
falta o CUE/ISO PCE ou filme de entrada do Mednafen. A `STG1A` continua sem o
HUD e os diálogos do PCE, rota completa, colisões, inimigos, ataques e saídas.
Naquele ponto, o modo PAL 320×240 também estava fora da build ativa.

## Continuação PAL e roadmap PCE — 3 de dezembro de 2026

Estado retomado na branch `checkpoint/2026-12-01-frames`, commit
`a2b4dd8` (`Restore and verify the complete STG2C boss and flame`). O working
tree já estava bastante modificado; nenhuma alteração preexistente foi limpa
ou descartada. A revisão deste turno atualiza `docs/stage-status.md` e
`docs/hardware-limits.md`; os arquivos de assets e protótipos continuam no
working tree.

- `game/src/stage1a_state.c` agora carrega um plano BAT 40×32, com 188 tiles;
  as 30 linhas visíveis em PAL H40/V30 são 320×240, e as duas linhas extras
  permitem aplicar VSRAM +9. Os fundos ocupam as linhas CRAM 0–2 e a paleta do
  ator usa a linha 3.
- `game/makefile` aceita `VIDEO=PAL`; `tools/build_megacd.ps1` aceita região,
  vídeo e nome de saída. A build oficial `EU/PAL` terminou com sucesso em
  `build/valis3-stage1-pal-40x32.iso`; o CUE de teste está em
  `build/stg1a-review-20261203/pal-runtime-40x32/`.
- O diretório do Genesis Plus GX configurado localmente só tem
  `bios_CD_U.bin`. A ISO EU/PAL para no aviso de incompatibilidade regional
  com essa BIOS, então não foi possível certificar os 50 Hz nem a paleta H40
  do ator. Uma build experimental `US/PAL`, criada apenas para boot local,
  gerou frames 320×240 a 59,923 Hz: o fundo do BAT passou a comparação em
  100% dos pixels fora do ator (incluindo a faixa extra à direita e as linhas
  inferiores), mas a comparação do ator H40 falhou. Esse resultado misto não
  é aprovação do alvo PAL. Os testes de pose e patrulha de `STG3A` em H32
  passaram nessa build de diagnóstico. A tentativa de escrever a CRAM
  diretamente foi removida porque não corrigiu a divergência.
- A pasta `H:\mednafen-1.32.1-win64\mcs` contém quatro slots: `STG2A` (dois),
  `STG2C` e `STG4A`; `mcs+` não contém estados. O arquivo `states/` do workspace
  tem oito saves arquivados: `STG1A` (um estado estático), `STG2A` (dois),
  `STG2C` (dois), `STG3A` (dois) e `STG4A` (um). Nenhum fornece gameplay
  ativo de STG1A. Os 20 snapshots do contact sheet permitem comparar poses, mas
  não sincronizar a reprodução das quatro áreas. O CUE/ISO PCE ou um filme
  Mednafen também não está no workspace.
- A extração corrigida de MODE1 gera 1.792 tiles por bloco no payload lógico
  +0x6000; os primeiros 1.024 batem com os índices PCE $100-$4FF nos saves
  STG1A e STG2A. O candidato STG1A $29F0 resolve 167/768 células, mas nenhuma
  janela BAT exata. Portanto, ele não confirma mapa e não recupera as três
  áreas ausentes.
- `docs/stage-status.md` agora lista a ordem PCE pelos dez setores do track 2:
  `STG1A`, `STG2A`, `STG2B`, `STG2C`, `STG3A`, `STG3B`, `STG4A`, `STG4B`,
  `STG4C`, `STG5A`. A rota de seleção atual permanece uma demonstração até a
  fase anterior estar jogável e ligada pelas saídas reais.

Os próximos passos desse registro foram parcialmente resolvidos na atualização
H40 abaixo. O bloqueio de 50 Hz e a falta das três áreas ainda permanecem.

## Atualização H40, HUD e comparações diretas — 3 de dezembro de 2026

O `STG1A` agora usa o conjunto combinado extraído do save: 188 variantes de
tile/paleta do playfield e 34 do HUD, com uma variante compartilhada (221 no
total). As cores do playfield e HUD ocupam as linhas CRAM 0–2; o ator usa a
linha 3. O VDP desenha o playfield 40×32 em H40/V30, mostra 40×30 células
(320×240), mantém VSRAM +9 no Plane A e põe o HUD fixo 16 pixels abaixo do
topo no Plane B. As 61 entradas de cor usadas cabem nas quatro linhas (64
posições CRAM).

- `tools/pack_stage1a_overlay.py` reproduz tiles, mapas, paleta e manifesto;
  `tools/pack_stage_actor_frames.py` gera os quatro quadros do jogador.
- `tools/test_stage_actor_frames.py --stage STG1A` compara os recortes PCE dos
  frames 100, 125, 225 e 250 com Mega CD 2550, 2412, 2603 e 2710. As diferenças
  de recorte vertical do contact sheet são 0, 0, 12 e 24 pixels. Os 2.337
  pixels opacos do ator passam em todos os quadros, com erro máximo 17. O fundo
  fora de HUD, ator e diálogo também passa nos pixels comparados. O HUD está
  alinhado, mas as barras e o relógio extraídos do save são estáticos; cerca de
  70% dos pixels de HUD correspondem às screenshots PCE.
- A build oficial `EU/PAL` compilou em
  `build/valis3-stage1-pal-40x32-hud.iso`. Para a captura local foi necessária
  uma build diagnóstica híbrida (`US` security + modo VDP `PAL`); ela mostra
  320×240 H40/V30 a 59,923 Hz. Sem
  BIOS EU compatível, a execução real a 50 Hz ainda não foi verificada.
- O atlas SAT do save estático não contém sprite desenhável. A extração
  corrigida contém 1.792 tiles e 20.480 bytes de dados variáveis/objetos ainda
  não decodificados. O save não mostra inimigos nem comportamento. O candidato
  de mapa $29F0 continua sem correspondência BAT exata. Faltam as outras três
  áreas, câmera, colisões, inimigos, ataques e saídas reais.

- A comparação foi ampliada aos 20 snapshots PCE do contact sheet. Todos os
  20 X de tela batem com a captura Mega CD correspondente; os pixels visíveis
  do ator passam a tolerância de 20 RGB, com erro máximo direto de 14. As
  quatro últimas capturas PCE cortam parte inferior do ator. O relatório e o
  montage estão no diretório de revisão H40.

As imagens completas e números estão em
[`direct-frame-check-3`](../build/stg1a-review-20261203/pal-runtime-40x32/direct-frame-check-3/);
veja também o [status atualizado das fases](stage-status.md). O próximo avanço
continua no `STG1A`: obter uma captura jogável de cada área ou decodificar os
dados de objetos/loader do bloco antes de criar inimigos e transições. Só
depois de ligar e validar as quatro áreas deve começar `STG2A`, seguindo os dez
blocos PCE em ordem de setor.

## Extração dos objetos do STG1A — 3 de dezembro de 2026

Retomada a partir do checkpoint anterior. A compilação corrente está em
`build/valis3-stage1a-rooms-pal.iso` (EU/PAL, H40/V30, 320×240), sem teste de
boot: a máquina local ainda não tem BIOS EU compatível. O alvo continua 50 Hz;
o único diagnóstico local híbrido US/PAL reportou 59,923 Hz, não os 50 Hz do
alvo EU/PAL.

- Os quatro mapas runtime continuam reconstruídos pelo inicializador `$42A3`.
  `tools/compare_stg1a_room_pack.py` compara cada recorte 40×32 e o HUD 40×4
  com BAT/VRAM/CRAM do PCE: 81.920 pixels de cenário e 10.240 pixels de HUD
  por área, **zero diferenças de cor** depois da conversão. O atlas usa 608
  tiles de cenário/HUD, 192 do ator e um tile vazio, total 801/2.048 slots.
- Os handlers `$6E46/$6E5C` instanciam os tipos 17, 22, 19 e 20. Os registros
  têm classe/estado/animação/paleta `50/00/2C/02`, `54/08/33/00`,
  `50/00/1E/05` e `50/00/1F/05`. O script
  `tools/extract_stg1a_event_objects.py` exporta 12 quadros a partir de
  `$A7E4`, usando a paleta de sprites residente em CDRAM `$A464`.
- `tools/probe_stg1a_event_animations.py` executa os passos originais `$67F7`
  e `$67DD`, sem ler disco. Os tipos 17/22 ficam nos quadros `$65/$7D`; o tipo
  19 alterna `$32/$33` a cada duas atualizações; o tipo 20 percorre `$34–$3B`
  também a cada duas. Isso valida somente a escolha e o ritmo dos quadros,
  não IA, movimento, dano ou colisão.
- `tools/pack_stg1a_event_objects_md.py` prepara os recursos por área sem
  alterar as paletas de cenário/HUD/Valis. Usa 24 tiles de sprite na área 2
  (825 totais) e 218 na área 3 (1.019 totais). Os tipos 19/20 preservam 100%
  das cores na linha 3; tipo 17 preserva 36,9% na linha 3; tipo 22 preserva
  10,5% na linha 2. Esses dois últimos requerem ajuste visual. O [relatório
  pixel a pixel](../build/stg1a-review-20261203/event-objects/md-adaptation/report.json)
  e o [atlas de comparação PCE/MD](../build/stg1a-review-20261203/event-objects/md-adaptation/room2_frame_comparison.png)
  estavam em `build/`; naquele checkpoint, as sprites ainda não eram desenhadas
  por `STAGE1A.MMD` (a integração está registrada na seção seguinte).
- Os handlers passam X em `$D6` e Y em `$D7`; `$5729` guarda coordenadas 12.4
  em `$2569/$2582` (X) e `$2537/$2550` (Y). Câmera X é 2048 px na área 2 e
  2560 px na área 3; Y=0. `tools/probe_stg1a_event_objects.py` executa o
  inicializador, o handler real e `$584D`: tipo 17 fica em `(2168,208)`; tipo
  22 em `(2632,32)`; tipo 19 move Y de 32 para 44 px; tipo 20 move Y de 288
  para 294 px em 16 atualizações da PCE.
- `tools/probe_stg1a_event_render.py` chama `$5B96` e verifica as entradas SAT
  emitidas por `$7952/$796C/$D4BE`. Os quatro layouts de componente batem com
  os descritores. As âncoras de tela são `(120,200)` para tipo 17 na área 2;
  `(72,24)`, `(168,24)` e `(168,280)` para tipos 22, 19 e 20 na área 3. O
  bit alto do evento 17 confirma o flip horizontal. As [cenas PCE/MD](../build/stg1a-review-20261203/event-objects/runtime-scenes/)
  mostram os sprites do renderizador PCE sobre os mapas comparados com a
  renderização de assets Mega Drive 320×240; os fundos não têm diferenças de
  cor. A cena Mega Drive é render de assets, não captura do emulador.
- A pasta local `H:\mednafen-1.32.1-win64\mcs` não contém save de gameplay
  `STG1A`, e não há CUE/ISO PCE nem filme de entrada no workspace. Os 20
  recortes do contact sheet continuam sendo amostras selecionadas; por isso
  não há comparação sincronizada de gameplay nem nomes/IA confirmados para os
  IDs. O renderizador, posições SAT, quadros e paletas agora têm comparação
  por área baseada no código PCE.

Naquele checkpoint, a próxima ação era integrar quadros e âncoras ao SAT,
portar animação e movimento Y para o PAL, ajustar as cores dos tipos 17/22 e
validar a build com BIOS compatível. A integração foi concluída no trecho
seguinte; ainda faltam física, colisão, ataques, HUD animado e saída da área 4.
Só após
`STG1A` estar jogável e as quatro áreas ligadas, iniciar `STG2A` e seguir os
demais blocos do track 2 em ordem.

## Continuação — integração dos objetos no Mega Drive

`tools/pack_stg1a_event_objects_md.py --emit-game-assets` agora gera
`game/src/stage1a_event_assets.h` e os dois bancos de tiles de evento. O módulo
`STAGE1A.MMD` carrega os bancos a partir do tile VDP 801 e liga os sprites dos
quatro eventos observados ao SAT do ator. As posições e o flip seguem o probe
PCE `$5B96`; os tipos 19/20 usam as animações e velocidades verticais medidas
em 12.4. No build PAL, o acumulador 6:5 mantém 60 atualizações por segundo
para esses objetos em 50 quadros de tela; a simulação provisória do jogador
ainda não usa esse relógio de origem.

A build `EU/PAL` concluiu e produziu `build/valis3-stage1a-pal.iso`
(3.123.200 bytes). Isso confirma compilação e link, mas ainda não boot: falta
uma BIOS EU disponível no Mednafen local. A comparação visual usa o
renderizador e as tabelas SAT do PCE contra a cena 320×240 montada com os assets
do Mega Drive; ainda não existe replay de gameplay sincronizado.

O módulo segue como protótipo navegável entre quatro previews. Para terminar
STG1A, ainda faltam física real do jogador, câmera, colisão, ataques/dano,
classificação e IA dos eventos, HUD animado e saída/transição da quarta área.
Os tipos 17/22 também precisam de revisão de paleta em captura de gameplay.
Não iniciar STG2A até essas áreas formarem uma fase jogável; depois seguir os
demais blocos PCE na ordem do track 2.

## Continuação — mapas longos e física PCE para STG1A — 3 de dezembro de 2026

Retomada a partir do status acima. O usuário indicou
`H:\mednafen-1.32.1-win64\mcs` e `mcs+`; a primeira tem slots STG2A (dois),
STG2C e STG4A, e a segunda não tem arquivos de estado. Nenhum é gameplay
STG1A. Continuei por
probes das rotinas PCE e comparação quadro a quadro; não há CUE/ISO PCE nem
filme de entrada no workspace.

- A varredura da primeira área executa o laço completo de rotinas PCE e move a
  câmera em passos de 16 px até X=512. Como o PCE recicla índices de tile
  durante o streaming, cada célula usa o padrão da última VRAM em que apareceu
  dentro do viewport PCE 256×224. O mapa convertido tem 104×30 células,
  armazenadas por coluna, e o módulo o percorre com um ring de 64 colunas do
  Plane A. `tools/compare_stg1a_stream_map.py --room 0` compara 33 posições:
  1.892.352 pixels sobrepostos, zero diferenças de cor. Colunas 96–103 vêm do
  BAT lookahead e não aparecem no viewport PCE.
- A terceira área (ID PCE 2) tem um mapa longo de 200×30 células. A nova
  captura percorre a câmera de X=2560 a X=3840 em 80 atualizações e salva
  snapshots de VRAM. O asset convertido é
  `game/res/gfx/stage1a_room2_stream_map.bin` (12.000 bytes). A comparação de
  81 posições encontra 4.644.864 pixels exatos, sem diferenças. Colunas
  192–199 são lookahead fora do viewport PCE. O asset está empacotado, mas a
  câmera dessa área ainda não está ligada ao módulo porque os controles PCE
  isolados não movem o jogador.
- A atlas tem 644 variantes de tile de fundo/HUD, mais 192 tiles do ator e um
  tile vazio: 837 slots; as sprites de evento levam o maior uso a 1.055 de
  2.048 tiles. As quatro comparações dos mapas/HUD estáticos continuam exatas.
  Fundo/HUD usam as linhas CRAM 0–2 e Valis a linha 3; o módulo PAL usa H40/V30
  a 320×240 com o HUD fixo no Plane B.
- `$4CD9` e `$62AD` foram executados no PCE com entrada sintética. A aceleração
  horizontal é ±4 até velocidade 20; o deslocamento máximo é 1,5 px por
  atualização e o atrito neutro reduz a velocidade em 1. O salto começa em
  velocidade vertical −5, mantém a subida por até 19 atualizações e a gravidade
  sobe até 10. Na área 1, o chão é y=208, a câmera segue perto de X=143 e a
  saída é x=752. Na área 2, o chão é y=208 até x=128, há um vão em x=136–248 e
  o chão volta em x=256; durante a queda, a colisão prende X em 155 abaixo de
  y=248, e a saída dispara ao chegar em y=368. Esses limites e a física agora
  são usados nas duas primeiras áreas do 68000. O PAL mantém 60 passos de fonte
  por segundo com acumulador 6:5 em 50 quadros.
- Checkpoints STG1A agora guardam área e posição em bandas de 2 KiB com uma
  marca explícita; o leitor continua aceitando o formato anterior de posição
  curta. O build EU/PAL foi recompilado em
  `build/valis3-stage1a-stream-physics-pal.iso` (3.131.392 bytes). Build e link
  passaram. A ISO não iniciou porque o emulador local não tem BIOS EU; H40 a
  320×240 e 50 Hz ainda não foram verificados no emulador.

Próxima ação: decodificar a entrada e a câmera da terceira área durante a
transição real em `$78E8/$E3C4`, ligar o mapa de 200 colunas, depois mapear a
quarta área e o handoff `$CE9E`. Fechar ataques, dano, comportamento dos
eventos e a conclusão jogável de STG1A antes de seguir a ordem PCE `STG2A`,
`STG2B`, `STG2C`, `STG3A`, `STG3B`, `STG4A`, `STG4B`, `STG4C` e `STG5A`.

## Continuação — integração da área 4 e varreduras PCE/MD — 3 de dezembro de 2026

- A comparação quadro a quadro agora inclui a área 4 (ID PCE 3). O mapa
  `game/res/gfx/stage1a_room3_stream_map.bin` tem 53×30 células e é ligado ao
  módulo. `stage1a_state.c` carrega as 53 colunas no Plane A H40, usa scroll
  vertical zero para alinhar o viewport e subtrai a câmera da posição do ator.
  Ao retomar um checkpoint nessa área, o movimento medido aplica aceleração,
  salto, gravidade, piso em y=208, parede em x=248 e câmera de x=0 a 105.
- A varredura horizontal da fonte PCE entre X=0 e 105 compara oito viewports
  de 256×224 com o mapa Mega Drive: 458.752 pixels sobrepostos, zero diferenças
  de cor. Somadas às áreas 1 e 3 (ID PCE 2), as três comparações cobrem
  6.995.968 pixels sem diferenças. As bordas além do viewport PCE continuam
  sendo dados de lookahead e não são validadas por screenshot de origem.
- A área 4 sustenta a personagem no Y global PCE 720 em 32 pontos entre X=0 e
  248. No trace com direita, ela para em X=248/câmera 105; após 88 atualizações
  adicionais a fonte entra em `$C23C` e transfere para `$E3C4`. O destino do
  handoff ainda não está identificado, então o port não conclui automaticamente
  o estágio nessa parede.
- A área 3 ainda é o bloqueio da progressão. Com direita e com direita+salto
  por 120 atualizações, os probes da fonte mantêm a personagem em `(160,64)` e
  a câmera em X=2560. A varredura de 41 quedas também não estabiliza no piso,
  indicando que o save estático não ativou a física normal nessa área. O mapa
  200×30 permanece extraído e comparado, mas não ligado ao controle em jogo.
  Seguindo a saída da área 2 pela rotina `$78E8`, a fonte muda o índice para 2
  na atualização 108 e para em `$E3C4`. Reexecutar o inicializador/handler da
  área 3 a partir daí mantém o mesmo bloqueio; ainda falta seguir a transferência
  de CD para recuperar o estado completo que ativa o controle.
- Corrigi `tools/probe_stg1a_floor.py`: a chamada do handler de eventos usava um
  nome inexistente; agora usa `call_source`. A varredura da área 3 terminou,
  mas não obteve leituras de piso utilizáveis.
- A build EU/PAL recompilou e linkou em
  `build/valis3-stage1a-stream-physics-pal.iso` (3.135.488 bytes). A BIOS EU
  continua ausente no Mednafen local, portanto não há boot real em 50 Hz.

Próximo: ativar/recuperar o estado de controle real da área 3 e medir sua
câmera/colisões; seguir `$CE9E` e o handoff `$C23C/$E3C4` até confirmar a
próxima cena; integrar saída de STG1A, ataques/dano, inimigos e HUD. Só iniciar
`STG2A` quando as quatro áreas de `STG1A` formarem um percurso completo, depois
seguir os demais blocos na ordem do track 2.

## Continuação — evidência do dispatcher completo PCE — 3 de dezembro de 2026

- Os probes anteriores chamavam 28 rotinas de frame diretamente e omitiam a
  preparação de quadro feita por `$42D8` (`$6DAE/$53F1`). Essa sequência não
  representa o loop completo e produziu falsos pontos de parada. O probe agora
  chama `$42D8` uma vez por atualização, limpa a SAT de software como faz o
  chamador do jogo e não executa um handler de eventos adicional.
- Em 400 atualizações neutras completas na área 3, o tipo 19 chega a Y=332, o
  tipo 20 a Y=438 e o tipo 22 a Y=232; os três continuam se movendo. A regra
  Mega CD que congelava em Y=320/anchor 312 foi removida; sprites agora são
  limitados pelo viewport 320×240. O tipo 22 também foi ajustado no port para
  avançar 8 unidades 12.4 (0,5 px) por atualização PCE. Trace corrigido:
  `build/stg1a-review-20261203/event-objects/outer-loop-room2-400.json`.
- No mesmo replay, a SAT de origem está vazia a partir do update 10 até o 400.
  As posições posteriores confirmam atualizações internas dos objetos, não
  comportamento visual em gameplay. O montage PCE dos updates 1/100/200/400
  está em `build/stg1a-review-20261203/event-objects/pce-room2-neutral-samples-1-100-200-400.png`.
- O loop completo da área 3 também encontrou o bloqueio de controle: `$21` bit
  2 está ativo e `$4CD9` retorna antes da física. Remover o bit apenas para
  diagnóstico permite mover e cair, mas não demonstra que o save está em um
  estado jogável. A câmera interna avança enquanto o BYR do VDC permanece 56;
  a câmera final da área precisa do estado real de gameplay e da transferência
  de CD. O handoff `$04`→`$E3C4` continua sem confirmação como saída de área.
- A build EU/PAL foi refeita após as correções e gerou
  `build/valis3-stage1a-stream-physics-pal.iso` (3.135.488 bytes). A BIOS EU
  local continua ausente, então o runtime real a 50 Hz segue sem verificação.
- A entrada `$22` (pressionado) / `$23` (mantido) foi rastreada no código PCE;
  o mapeamento desses bits para botões físicos ainda não foi confirmado. No
  estado estático disponível, room ID 3 está em modo `$2378=0`. Uma pressão
  sintética de `$22=$02` no room ID 3 (quarto room indexado) passa
  por `$4FC4`, escolhe o estado `$243C=$06` e ajusta `$239A=10`; o SAT muda de
  quatro para cinco entradas no primeiro update. `$243C` segue em 6 até o
  update 23 e volta a 0 no 24, mas o SAT de ação deixa de desenhar no update 13.
  O SAT neutro deixa de desenhar no update 17, então o loop sintético não mede a
  duração completa da animação. O significado visual e qualquer efeito de
  espada, colisão, dano ou reação de inimigo continuam sem confirmação. O
  [comparativo PCE/MD](../build/stg1a-review-20261203/action-input/pce-action-vs-megadrive-current.png)
  mostra o primeiro update; o painel MD usa mapa e ator idle renderizados por
  software, não é captura de emulador. O [montage dos 12 updates visíveis](../build/stg1a-review-20261203/action-input/pce-action-first-12-updates.png)
  e os traces PCE ficam em `build/stg1a-review-20261203/outer-loop/` e
  `build/stg1a-review-20261203/action-input/`.
  Uma chamada separada de `$CE9E` retorna após 246.473 instruções da CPU, sem
  leituras de disco.
- Na área 3 (room ID 2), `$21` bit 2 impede a física no dispatcher completo.
  Com o bit presente, o jogador não se move; removê-lo só é um override de
  diagnóstico. `$22=$04` sai por `$CCF0` até o sentinela `$E3C4` tanto nos
  room IDs 1 e 2, com o estado da CD ainda fora do probe. Não é possível
  classificá-lo como saída da área. Relatórios em
  `build/stg1a-review-20261203/button-scan-room2/` e
  `build/stg1a-review-20261203/bit04-checks/`.

Próximo: recuperar um estado realmente jogável da área 3; classificar a
composição iniciada por `$22=$02` e os testes de colisão/dano no PCE; classificar
o despacho `$CE9E` e seguir `$C23C/$E3C4` até a próxima cena; ligar as quatro
áreas de STG1A com HUD e saídas confirmadas. A pasta local `mcs` ainda não tem
save STG1A de gameplay. Depois, seguir a ordem do track 2: `STG2A`, `STG2B`,
`STG2C`, `STG3A`, `STG3B`, `STG4A`, `STG4B`, `STG4C` e `STG5A`.

## Continuação — sprites da área 3 e comparação quadro a quadro — 3 de dezembro de 2026

- A partir do save estático STG1A, o dispatcher PCE `$42D8` rodou 1.027
  updates neutros no room ID 2. O BYR do VDC ficou em `(0,56)`; o índice mudou
  para a área 4 (ID 3) no fim e o probe parou no endereço residente de espera
  `$E3C4`; isso não identifica um módulo ou saída de disco. O gate `$21` bit 2
  continuou ativo, então a sequência é automática e não comprova gameplay.
- O extrator gerou 23 estados BAT 40×32, 111 tiles de fundo (1055–1165) e dez
  patches de sprite 32×32 / 160 tiles (1166–1325). A paleta temporária usa 13
  cores na linha CRAM 3 até o update 9; no update 608 entra a paleta do script.
- `tools/compare_stg1a_room2_script.py` compara os 1.027 quadros PCE com o
  render de software do Mega Drive no recorte comum 256×224: **58.892.288
  pixels, zero diferenças**. O viewport Mega Drive é 320×240; essa comparação
  não é uma captura do emulador, e as 64 colunas/16 linhas excedentes não têm
  pixels PCE correspondentes.
- `tools/build_megacd.ps1 -Region EU -Video PAL -OutputName valis3-stage1a-room2-script-pal.iso`
  compilou `build/valis3-stage1a-room2-script-pal.iso` (3.203.072 bytes). A
  BIOS EU ainda não está no emulador local, então a execução 50 Hz não foi
  verificada.
- No diagnóstico de área 4 com o gate de controle removido, direita leva o
  player a `(240,720)` com câmera X=97. O loop para no mesmo endereço de espera
  em `$E3C4`, ainda com room ID 3; o handoff final continua sem classificação.
  Trace: `build/stg1a-review-20261203/full-frames/room3-right-300.json`.

O status detalhado e os links dos traces/assets estão em
`docs/stage-status.md`, seção “Area 3 full-loop script and frame comparison”.
Próximo: validar o uso desses sprites no VDP, concluir a saída da área 4 e ligar
o destino STG2A. O trace observado da área 3 é um auto-script com o controle
bloqueado durante as 1.027 atualizações. Depois seguir a ordem PCE do track 2.

## Continuação — saída da área 4 e handoff para STG2A — 3 de dezembro de 2026

- Revisei o dispatcher completo e descobri que `$E3C4` é somente o loop de
  espera por VSync. Uma chamada direta de `$CE9E` também não inicia a próxima
  cena: alterou 8.377 bytes de VRAM sem mudar a imagem visível nem ler CD.
- Como os saves de `mcs` não incluem STG1A e o caminho `mcs+` não existe, usei
  o save estático, input sintético para a direita, o dispatcher PCE `$42D8` e a imagem CUE/BIN
  original. O probe libera VSync manualmente; portanto os quadros são evidência
  de rotina fonte, não um replay nativo do Mednafen.
- Na área 4, o jogador chega a X=242 no update de origem 143; o modo muda e o
  script avança. A parede segura X=248 até o update 150. No update 238, 95
  updates após o gatilho, o room ID reinicia e a CD pede os setores 3440–3441;
  o quadro mostra `Ver. 3.00 / JUST A MOMENT...`. Um trace neutro de 300 updates
  não pede setores. Esses setores mostram o início do loader, mas não identificam
  por si só o módulo carregado como STG2A.
- `game/src/stage1a_state.c` agora reproduz o atraso de 95 updates de origem ao
  alcançar X=242 e chama `engine_transition_scene(FILE_STAGE2_MMD, ..., 32, 160)`.
  O destino segue a ordem da campanha documentada no disco; a execução no Mega
  CD ainda precisa de captura para confirmar o handoff.
- A build EU/PAL com essa transição compilou em
  `build/valis3-stage1a-exit-pal.iso` (3.203.072 bytes). Não foi possível abrir
  o runtime local: a janela do Mednafen retornou `failed to activate captured
  window`, e a configuração local não tem BIOS EU. A build, portanto, não foi
  verificada em emulador/hardware.
- Traces PCE, snapshots de WRAM e quadros capturados: `build/stg1a-review-20261203/area4-cd-backed/`.
  A situação atual e os pendentes estão em `docs/stage-status.md`, seção
  “Area 4 exit and STG2A handoff”.

Próximo: obter uma captura de execução Mega CD ou BIOS EU para confirmar a troca
de módulo; terminar o caminho interativo da área 3, ataques/dano e IA dos eventos.
Com STG1A fechado, seguir a ordem dos blocos PCE: STG2A, STG2B, STG2C, STG3A,
STG3B, STG4A, STG4B, STG4C e STG5A.

## Continuação — quadros visuais da ação de STG1A — 3 de dezembro de 2026

- Como os diretórios informados não continham um save de gameplay de STG1A,
  capturei uma sequência de 12 updates da rotina PCE a partir do save estático,
  usando `$22=$02` sintético. Isso fornece os quadros visuais, mas não confirma
  qual botão físico gera a ação nem hitbox, dano ou reação dos inimigos.
- `tools/pack_stg1a_action.py` gera `game/res/gfx/stage1a_action_sprites.bin` e
  `game/src/stage1a_action_assets.h`. O pacote ocupa 92 tiles MD a partir do
  índice 1055 (termina em 1146). A linha CRAM 3 contém as cores de ação; a
  paleta PCE 5 é exata e a 6 é quantizada. Na primeira passagem, o objeto
  `pattern962` foi atribuído à linha CRAM 2 usando o VCE salvo, cuja paleta 8
  está zerada. A auditoria posterior abaixo substitui esse mapeamento por uma
  adaptação candidata da tabela PCE em CDRAM, ainda sem validação de runtime.
- Integrei a animação visual de 12 updates em `stage1a_state.c`. A/C no Mega
  Drive acionam essa sequência por escolha de implementação; B continua sendo
  salto. Isso ainda não implementa ataque com dano.
- Um trace PCE completo combinado (`$22=$02`, `$23=$20`) mantém X=32 durante
  os 12 updates de ação; no trace só com direita, o movimento começa no update
  4. O bloqueio de movimento da animação no port segue esse comportamento. Os
  traces estão em `build/stg1a-review-20261203/action-input/`.
- A comparação por software cobre 12 quadros de 256×224 (688.128 pixels):
  2.334 pixels divergentes no total, máximo de 258 por quadro, erro médio de
  canal máximo 0,2909, e igualdade exata no último quadro. O comparador usa a
  captura PCE e uma renderização por software dos assets MD, não uma captura do
  emulador. Relatório, atlas e imagem estão em
  `build/stg1a-review-20261203/action-port/`.
- A build EU/PAL `build/valis3-stage1a-action-pal.iso` compilou com 3.207.168
  bytes. Ainda falta executá-la no Mega CD; o setup local continua sem BIOS EU
  e a janela nativa do Mednafen não pôde ser ativada.

Próxima sequência: confirmar no runtime a transição área 4 → STG2A e capturar
gameplay com controles verificados para integrar colisões/dano e resposta dos
inimigos. A captura PCE da área 3 é auto-scriptada por 1.027 updates; não há
fase interativa nesse trace. Depois de fechar STG1A, seguir STG2A,
STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C e STG5A.

## Correção — inventário dos saves Mednafen — 3 de dezembro de 2026

A extração dos slots completos encontrou sete saves, não quatro como registrado
nas verificações anteriores. Os slots `.mc4`, `.mc5` e `.mc9` tinham ficado fora
da listagem anterior. Os metadados CDRAM identificam:

| Slots | Bloco PCE | Extração |
|---|---|---|
| `.mc0`, `.mc1` | STG2A | `build/mednafen-mcs/slot0`, `slot1` |
| `.mc2` | STG2C | `build/mednafen-mcs/slot2` |
| `.mc3`, `.mc9` | STG4A | `build/mednafen-mcs/slot3`, `slot9` |
| `.mc4`, `.mc5` | STG3A | `build/mednafen-mcs/slot4`, `slot5` |

Nenhum é STG1A; portanto a análise dessa fase continua baseada no save estático
e nas rotinas PCE quadro a quadro. O caminho informado `mcs+` não existe no
disco. Os saves extraídos ficam disponíveis para uso quando a campanha chegar
aos respectivos blocos na ordem PCE.

Também confirmei que o trace PCE da área 3 mantém `$21` bit 2 setado por todas
as 1.027 atualizações antes de avançar para a área 4. O port reproduz esse
intervalo como auto-script; não há uma fase de controle do jogador nessa
captura. O caminho interativo da área 3 deixa de ser tratado como lacuna; o
hand-off no Mega CD, dano/resposta de inimigos e IA completa ainda precisam de
confirmação ou comportamento fonte equivalente.

## Continuação — polling do controle PCE — 3 de dezembro de 2026

- Ampliei `tools/capture_runtime_state.py` para aceitar `--joy-low` e
  `--joy-high` e registrar writes aos buffers de input da zero-page.
- Com VSync real do System Card, PCE I (`joy_low=0x0E`) aparece como `$01` no
  campo de input atual `$2228`; PCE II (`joy_low=0x0D`) aparece como `$02`. O
  nibble de direções ficou neutro.
- O array de novos presses em `$222D` mostra `$08 01 01 01 01` para I e
  `$08 02 02 02 02` para II no IRQ 5, e depois zera. A zero-page `$22/$23`
  ficou zerada nesses estados estáticos. Portanto a
  igualdade numérica entre PCE II e o trace sintético `$22=$02` não confirma que
  II gera o ataque; A/C no Mega Drive seguem como escolha de implementação.
  Relatórios: `build/stg1a-review-20261203/action-input/physical-i-vsync.json`
  e `physical-ii-vsync.json`.

## Continuação — ação limitada à área 4 — 3 de dezembro de 2026

- Comparei 12 quadros por área com o mesmo trace PCE sintético `$22=$02`,
  contra o estado neutro. Nas áreas 1 e 2 houve zero pixels diferentes em
  todos os quadros; repetir com `$23=$02` também não alterou pixels nem estado
  do jogador. Na área 4, o golpe mudou 12.770 pixels somados nos 12 quadros.
- A comparação é da rotina PCE `$42D8` iniciada no save estático, não é filme de
  gameplay e não confirma o botão físico, acerto ou dano. As imagens por quadro,
  traces, contagens e diferença visual estão em
  `build/stg1a-review-20261203/action-areas/`.
- Em `game/src/stage1a_state.c`, restrinjo o carregamento e o desenho desses
  92 tiles de ação à área 4 (`room == 3`). As áreas 1 e 2 mantêm física e
  movimento medidos; a troca evita uma DMA de 2.944 bytes ao carregar essas
  salas.
- A compilação EU/PAL terminou sem erros usando
  `.\tools\build_megacd.ps1 -Region EU -Video PAL -OutputName valis3-stage1a-action-area4-pal.iso`.
  O ISO de diagnóstico tem 3.207.168 bytes em
  `build/valis3-stage1a-action-area4-pal.iso`. `git diff --check` não encontrou
  whitespace inválido nos arquivos editados; apenas sinalizou a conversão LF/CRLF
  já esperada pelo workspace Windows.
- Não executei o ISO: a configuração disponível só tem BIOS US, incompatível
  com o binário EU. A transição para STG2A, 50 Hz real, controle físico, dano e
  resposta/IA dos inimigos seguem sem validação.

Próxima ação concreta: usar um save Mednafen ou filme de gameplay que esteja
realmente em STG1A e uma BIOS EU para o handoff PAL. Os sete slots encontrados
em `H:\mednafen-1.32.1-win64\mcs` são STG2A, STG2C, STG3A e STG4A; nenhum
fornece gameplay de STG1A. Depois de fechar STG1A, seguir STG2A, STG2B, STG2C,
STG3A, STG3B, STG4A, STG4B, STG4C e STG5A.

## Continuação — paletas iniciais de evento STG1A — 3 de dezembro de 2026

Este registro descreve o pacote Type 17 inicial, antes da sequência temporizada
45. Os números atuais do pacote completo estão na retomada mais recente ao fim
deste arquivo.

- Atualizei `tools/pack_stg1a_event_objects_md.py` para buscar cores exatas em
  slots CRAM que o BAT/HUD da área 2 e o jogador não referenciam. O evento tipo
  17 fica dividido em quatro camadas, uma para cada linha de paleta, mantendo o
  limite de 64 cores.
- Os sete slots reutilizáveis são: linha 0, índices 14 e 15; linhas 1 e 2,
  índice 15; linha 3, índices 11–13. O inventário confirma que os valores de
  paleta usados pelo cenário e pelo jogador não mudaram.
- A comparação dos 567 pixels opacos do evento agora dá 555 pixels RGB exatos
  (97,88%; erro RGB absoluto médio 0,388), contra 61,90% antes das quatro
  linhas. O sprite ocupa 96 tiles/3.072 bytes a partir do tile VDP 837 e usa no
  máximo oito chunks SAT; o jogador usa quatro. Relatório, imagem e análise de
  paleta ficam em `build/stg1a-review-20261203/palette-line-layers/`.
- A build EU/PAL `build/valis3-stage1a-palette-layers-pal.iso` concluiu com
  3.209.216 bytes. O código foi compilado, mas o ISO ainda não foi executado:
  continua faltando BIOS EU e save/filme de gameplay realmente situado em
  STG1A.
- `git diff --check` permanece sem erros de whitespace; o py_compile do
  empacotador terminou sem erro.

## Anotação anterior, corrigida abaixo — recursos da área 3 — 3 de dezembro de 2026

A hipótese registrada nesta anotação foi substituída pela auditoria de
dependências abaixo; os números e a justificativa seguintes descrevem o estado
anterior, não o empacotamento atual.

- O roteiro automático de 1.027 updates desenha os sprites da captura de roteiro
  via `stage1a_draw_room2_script_sprites`; o ramo não chama
  `stage1a_draw_event_sprites`. Removi os 218 tiles de eventos tipo 22/19/20 do
  bloco de recursos do módulo e da DMA da área 3. Os arquivos continuam em
  `game/res/gfx/` e no relatório de extração para futura lógica interativa.
- A build EU/PAL resultante está em
  `build/valis3-stage1a-palette-layers-script-dma-pal.iso` e mede 3.203.072
  bytes, 6.144 bytes a menos no ISO que a build imediatamente anterior. É apenas
  compilação; ainda requer BIOS EU para checar no Mega CD.
- Também comparei um update sintético com `$22=$01` no dispatcher da área 4:
  houve quatro entradas SAT e `$2390` mudou. O trace `$22=$02` produz cinco
  entradas e a composição visual de ação. Isso diferencia os dois bits
  injetados, mas não confirma o mapeamento do controle físico nem dano. Frames e
  relatório ficam em `build/stg1a-review-20261203/action-input/room3-bit01*`.

Próxima ação: obter a BIOS EU e um save/filme ativo de STG1A para verificar as
camadas na tela, a transição para STG2A e os controles/dano. A sequência dos
blocos PCE após fechar STG1A é STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B,
STG4C e STG5A.

## Continuação — atlas e comparação de quadros corrigidos — 3 de dezembro de 2026

- A auditoria de dependências encontrou que 17 mapas tardios do roteiro
  referenciavam um padrão que antes era deduplicado contra a extração de sprites
  de eventos. O empacotador agora grava esse padrão também no atlas próprio do
  roteiro. Assim, o módulo não carrega o blob separado de eventos e os mapas
  continuam com todos os padrões válidos.
- O atlas de mapas do roteiro tem 112 tiles nos IDs 837–948; os dez patches de
  sprite somam 160 tiles nos IDs 949–1108. Os 23 mapas e os patches foram
  comparados nos 1.027 updates capturados: 58.892.288 pixels na área comum
  de 256×224, sem diferenças no renderizador de software. Isso não é uma
  captura do Mega CD em execução.
- A extração offline dos eventos da área 3 tem 398 tiles. Type 22 mapeia
  2.919/2.919 pixels opacos para RGB exato; Types 19 e 20 também permanecem
  exatos. O evento Type 17 da área 2 mapeia 555/567 pixels (97,88%) e usa 96
  tiles. Esses pacotes de análise não significam que os comportamentos dos
  inimigos estejam completos ou verificados.
- A build EU/PAL atual é
  `build/valis3-stage1a-palette-layers-vram-atlas-pal.iso` (3.203.072 bytes),
  compilada após o reempacotamento. Ainda falta executar em BIOS EU; o teste
  H40/PAL disponível usou segurança US e indicou 59,923 Hz, não 50 Hz.
- O probe sintético `$22=$01` na área 4 produziu quatro entradas SAT e alterou
  `$2390`; `$22=$02` produz cinco entradas e a sequência visual de ação. Isso
  distingue os bits injetados, mas não prova qual botão PCE os gera nem
  hitbox, dano ou resposta do inimigo. Os quadros e o relatório ficam em
  `build/stg1a-review-20261203/action-input/room3-bit01*`.
- O probe de controle com VSync real registra o bit mantido de I como `$01` e
  o de II como `$02` em `$2228`. A rotina PCE `$46E4` copia `$2228` para `$23`,
  mas copia `$222D` para `$22`; o novo-pressionamento tem cinco bytes e o replay
  estático deixa `$22/$23` em zero. Portanto `$22=$02` continua hipótese para
  a ação, não confirmação do botão físico nem de hit/dano.
- No loop completo `$42D8`, injetei por 30 updates o candidato lido do probe:
  `$22=$08` (primeiro byte de novo-pressionamento para II) e `$23=$02` (II
  mantido). Coordenadas, câmera, SAT e estado do jogador ficaram iguais ao
  neutro em 30/30 updates; `$22=$02` gerou a sequência visual de ação. Isso
  afasta a equivalência direta II→`$22=$02`, mas não identifica qual índice do
  array o caminho do jogador consome. Relatório:
  `build/stg1a-review-20261203/action-input/room3-pce-pad-II-candidate.json`;
  comparação: `build/stg1a-review-20261203/action-input/room3-pce-pad-II-candidate-comparison.json`;
  [comparação dos 12 quadros](../build/stg1a-review-20261203/action-input/ii-buffer-vs-action-12-frames.png).

Próxima ação: validar o handoff para STG2A e os controles/dano com um estado
ou filme que esteja em gameplay de STG1A e executar a build em BIOS EU. O
inventário de `H:\mednafen-1.32.1-win64\mcs` tem sete estados de blocos
posteriores, sem um estado ativo de STG1A. Depois de concluir STG1A, seguir a
ordem do disco PCE: STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C,
STG5A.

## Continuação — Type 16 da área 2, pacote CRAM/VRAM e build PAL — 3 de dezembro de 2026

O total e a métrica Type 17 abaixo eram os do pacote antes da inclusão dos
frames da sequência 45, agora atualizados na retomada ao fim do checkpoint.

- Para não inferir nomes ou IA pela aparência, tratei o Type 16 apenas pelo
  tipo/estado/animação observados no loop PCE. A telemetria no `$42D8` registra
  slot 22, estado `$03`, animação `$2E`, classe `$D0`, posição `(2296,144)` e
  spawn no update 2. A sequência observada nos 108 updates RIGHT muda em
  2/11/21/31/41/51/61/71/81/91/101; cada passo da tabela dura 10 updates.
  Evidência: `build/stg1a-review-20261203/room1-interaction/right-to-transition/room1-right-108-event-telemetry.json`.
- Ampliei a extração e o empacotamento do objeto. A tela de trabalho do decoder
  agora cresce conforme os offsets dos descritores; os nove quadros únicos
  deixam de ser cortados. A comparação direta da rotina `$5B96` confirmou quatro
  SATs por quadro e âncora `(246,138)`; usei essa âncora no alvo em lugar da
  estimativa pelos arrays de coordenadas. O painel e o relatório ficam em
  `build/stg1a-review-20261203/event-objects/runtime-scenes-type16/`.
- O perfil Mega Drive continua em 320×240 e 64 cores. Reservei três entradas
  CRAM da linha 3, não usadas pelo plano de fundo/jogador da área 2, para as
  três tonalidades mais frequentes do Type 16. Cada bloco de até 32×32 escolhe
  uma linha CRAM; assim, os nove quadros ocupam 432 tiles em vez de replicar a
  imagem inteira por linha. Naquela versão, somados aos 96 tiles do Type 17, o
  bloco usava 528 padrões, IDs 837–1364, abaixo do limite 2048. O Type 16 fica em 68,03% de
  pixels RGB exatos (MAE 8,382/255); o Type 17 fica em 79,89% (MAE 2,571/255).
  O painel da área 2 preserva zero divergências no fundo e os layouts SAT das
  duas salas relatadas são exatos. Esses painéis são renderizações de software,
  não capturas do Mega CD.
- `game/src/stage1a_state.c` inclui o Type 16 com spawn após dois updates,
  temporização observada da animação, âncora SAT e espelhamento do conjunto de
  chunks. A build EU/PAL compilou em
  `build/valis3-stage1a-type16-pal.iso` (3.217.408 bytes). O runtime com BIOS
  EU ainda não foi executado.

Próxima ação: rastrear as transições de estado, colisão e resposta a dano do
slot 22 e identificar o botão de ação a partir de gameplay PCE; validar o
handoff STG1A→STG2A e executar a imagem em BIOS EU quando disponível. A análise
de cenário/objetos ainda parte do save estático de STG1A com input sintético,
pois os sete saves locais são de estágios posteriores. Depois de completar
STG1A, seguir a ordem PCE já registrada: STG2A, STG2B, STG2C, STG3A, STG3B,
STG4A, STG4B, STG4C e STG5A. Não limpar nem substituir a árvore de trabalho já
modificada.

## Continuação — comparação quadro a quadro da queda na área 2 — 3 de dezembro de 2026

- Como não há save ativo de STG1A, executei 108 updates completos de `$42D8`
  a partir do estado estático, com RIGHT sintético (`$23=$20`). O renderizador
  agora pode salvar só o Plane A, sem SAT, e o comparador pode desativar o HUD
  do alvo para medir o fundo isoladamente.
- Os 108 quadros PCE de 256×224 foram comparados à sala 1 do Mega Drive,
  desenhada por software no alvo 320×240. A área comum soma 6.193.152 pixels,
  com zero divergências RGB. Isso verifica os dados do mapa no percurso da
  queda; não é captura do emulador Mega CD. Relatório e montagem:
  `build/stg1a-review-20261203/room1-interaction/frame-comparison/mega-drive-software/`.
- A fonte muda o índice de sala de 1 para 2 no update 108, quando Y do jogador
  chega a 368 pixels. O limite já implementado em `STAGE1A_ROOM1_EXIT_Y` bate
  com esse percurso PCE. O quadro 108 do trace é a entrada em área 3.
- A disassembly da rotina de ação mostra `$46E4` copiando `$222D` para `$22` e
  `$487C` testando o bit 1 de `$22`. A captura do System Card ainda não revela
  qual entrada/botão físico produz esse bit em gameplay; não alterei o mapa de
  controles por essa inferência.
- Atualizei `tools/probe_stg1a_action_loop.py`,
  `tools/probe_stg1a_outer_loop.py` e `tools/compare_stg1a_outer_loop.py` para
  capturas de fundo e seleção explícita do HUD. Usei as ferramentas para a
  comparação acima; não executei a build no Mega CD.

Próxima ação: rastrear no loop completo a visibilidade SAT e a animação do
objeto Type 17 da área 2, quadro a quadro, e comparar seus componentes com o
renderizador atual antes de ajustar a lógica. Em seguida, continuar a leitura
das rotinas de ação/colisão e validar o handoff PAL quando houver runtime
compatível. O estado Git segue na branch `checkpoint/2026-12-01-frames`, com
árvore de trabalho já modificada; preservar os arquivos existentes. Depois de
fechar STG1A, seguir STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C e
STG5A.

## Retomada — Type 17 da área 2 — 3 de dezembro de 2026

Revisei `docs/stage-status.md` e continuei a análise com o wrapper completo do
frame PCE `$42D8`. Os traces neutro e RIGHT, com 108 updates cada, trocam o
Type 17 do slot 23 para a animação 45/frame 102 no update 87 e copiam as
coordenadas do Type 16 no slot 22. O frame chega a 110 no update 108. O probe
isolado da tabela de animação `$B25C` confere os 12 frames e os 10 updates por
frame. Os arquivos estão em
`../build/stg1a-review-20261203/event-objects/type17-sat-trace/` e
`../build/stg1a-review-20261203/event-objects/animation-runtime-transition.json`.

Atualizei extração/empacotamento e `game/src/stage1a_state.c` para incluir os
frames únicos dessa animação e aplicar a troca no update 87. A área 2 agora
ocupa 960 tiles de eventos (IDs 837–1796): 528 Type 17 e 432 Type 16, somados
ao atlas base de 837 padrões. O total de 1.797 fica abaixo dos 2.048 padrões
de VRAM. A adaptação usa 320×240, quatro linhas CRAM de 16 entradas e chunks
no tamanho aceito pelo VDP. Type 17 fica em 75,35% de pixels RGB exatos (MAE
3,44/255); Type 16, 68,03% (MAE 8,383/255). Relatório e comparação:
`../build/stg1a-review-20261203/event-objects/md-adaptation-type17-transition/`
e `../build/stg1a-review-20261203/event-objects/runtime-scenes-type17-transition/`.

O primeiro trace SAT zerava o ponteiro, mas não executava `$D4B0`, a rotina PCE
que zera o cursor, seleciona a página `$3E` e inicializa `$309A=64`; `$D4BE`
consome esse orçamento de 64 sprites. A lista ficava vazia depois do update 8
por causa do harness. `call_source_frame` agora chama o `$D4B0` original antes
de cada `$42D8`. Nos updates 2 e 87, o wrapper emite nove entradas e os quatro
componentes de Type 16 e dois de Type 17 coincidem com os desenhos manuais em
padrão e posição. Os relatórios
corrigidos ficam em
`../build/stg1a-review-20261203/event-objects/runtime-scenes-type17-sat-audit/budget-restored-update2/report.json`
e `../build/stg1a-review-20261203/event-objects/runtime-scenes-type17-sat-audit/budget-restored-update87/report.json`.
O fundo mantém zero divergências nos 81.920 pixels comparados.

O trace de 120 updates mede a trajetória visual de Type 16 apesar de suas
coordenadas brutas permanecerem paradas: o SAT vai de `(246,138)` no update 2
a `(119,200)` no update 87. `$24BA` fornece velocidade horizontal Q4 `-24` e
`$24A1` começa em `31` para a velocidade vertical; esta cai uma unidade a cada
dois updates. No update 87 os valores trocam para X `40` e Y `-24`; a velocidade
horizontal diminui uma unidade a cada dois updates. Type 17 recebe a posição
pré-movimento de Type 16 `(120,200)` nesse update e passa a segui-lo com atraso
de um update. No update 120, as âncoras observadas são Type 16 `(184,150)` e
Type 17 `(183,152)`.

`game/src/stage1a_state.c` agora integra as velocidades Q4 e a fração de pixel,
faz a curva no update 87 e acompanha Type 17 um update atrás. A comparação
[`PCE ↔ Mega Drive`](../build/stg1a-review-20261203/event-objects/runtime-scenes-type17-sat-audit/budget-restored-update87/room1_pce_vs_md_scene.png)
usa a saída corrigida do wrapper, mas segue sendo offline, não uma captura de
Mega CD.

A build EU/PAL compilou em
[`build/valis3-stage1a-event-motion-20261203.iso`](../build/valis3-stage1a-event-motion-20261203.iso)
(3.235.840 bytes). Compilou após integrar o movimento Q4; não foi executada:
falta BIOS EU. Os sete saves em
`H:\mednafen-1.32.1-win64\mcs` pertencem a STG2A, STG2C, STG3A e STG4A; nenhum
está em STG1A. A árvore continua modificada; não limpar nem substituir os
artefatos preexistentes nem a ISO de `dist/`.

A opção de diagnóstico `--clear-zp21-bit2` limpa a máscara `$04`, usada para
investigar o gate da área 3. Neste estado de área 2, `$21=$08`, portanto essa
opção não muda o trace; não usar aquelas imagens como evidência de controle
liberado.

Próxima ação: validar em runtime compatível a trajetória atualizada e continuar
a análise do botão de ação, colisão/dano e handoff área 4→STG2A. Falta BIOS EU e os saves
disponíveis continuam sem STG1A para validar gameplay ativo em runtime.
Só então seguir a ordem PCE: STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B,
STG4C e STG5A.

## Comparação do formato de sprites — 3 de dezembro de 2026

Na branch `checkpoint/2026-12-01-frames`, commit `a2b4dd8`, examinei o
cabeçalho e o checksum da ROM local e comparei as tabelas SAT de 2.000 estados
Genesis e oito saves PCE. As métricas de tamanho, paleta e ocupação por linha
estão em [build/sprite-format-audit-20261203](../build/sprite-format-audit-20261203/).
O [relatório](sprite-format-comparison.md) registra o que é conhecido sobre
inimigos, itens, power-ups e efeitos e descreve o formato de poses da cidade.
A análise ficou no nível de metadados e código. A identificação de coletáveis
equivalentes entre as duas versões segue em aberto.

O empacotador `tools/pack_indexed_metasprites.py` gerou duas poses sintéticas
com 32 tiles compartilhados e 56 bytes de descritores. A decodificação
independente recompôs os pixels e o teste conferiu os limites de VRAM e as
diferenças H32/H40. Os resultados dessa etapa ficam no relatório, no novo
empacotador e no subdiretório de diagnóstico. O teste foi de software. A árvore
já continha muitas alterações, inclusive em `game/`, `tools/`, `docs/` e `build/`.

Próxima ação para um banco de arte própria no Sega CD: conferir o intervalo de
VRAM da sala e testar a tabela de poses com os demais atores e efeitos ativos
no mesmo quadro. O diagnóstico do Type 17 da entrada anterior segue pendente.

## Correspondência de itens e teste combinado no Sega CD — 3 de dezembro de 2026

Cruzei os manuais japoneses do Mega Drive e PC Engine por efeito. A tabela de
[correspondência](item-power-up-comparison.md) inclui cura, dois tamanhos de
cristal, potência, recarga, 1UP, magias elementais e caixas. O manual japonês
do MD troca os valores que o do PCE associa a S e B Magic. O relatório usa
2 MP e 8 MP como chave. O vínculo entre IDs e ocorrências no cartucho segue
em aberto. Os quatro tipos de item da cidade permanecem como protótipo.

O disco de diagnóstico em `build/megacd-sprite-mix-20261203/` iniciou com
BIOS US no Genesis Plus GX 1.7.6 em H40/NTSC, 320×224. O teste comparou o
banco na Word RAM 2M, os 53 tiles na VRAM e 13 entradas SAT encadeadas
com dois inimigos, três itens e duas instâncias de efeito sintéticos. O pico
foi de nove peças e 192 pixels por linha. Os quadros 1300 e 1325 passaram na
comparação integral de pixels em `verified/`. A configuração 2M no `sp_init`
resolveu o travamento no boot do primeiro ensaio.

Próxima ação para integração de arte própria: reproduzir a composição com o
mapa e HUD da cena de destino para testar a disputa por CRAM e VRAM.
O diagnóstico do Type 17 continua pendente.

## Coleta integrada na cidade do Sega CD — 3 de dezembro de 2026

Implementei cura de 4 e 16 HP, cristais de 2 e 8 MP, Power Up até o nível 3,
Energy Speed separado, 1UP até seis vidas, três elementos equipáveis e
caixas quebráveis com drops temporários. Uma caixa de potência rende 2 MP
no nível máximo. Os ícones e as posições foram feitos para os telhados da
cidade. As magias usam efeitos adaptados ao combate local. O checkpoint
de posição manteve seu formato.

O teste de coleta mostrou que a janela do HUD sobrescrevia os tiles dos
itens no antigo endereço `$A000`. O banco original desta integração foi
movido para os tiles 672–684, entre o atlas da sala e o das legendas. Mantive
o alcance básico da onda quando a barra do nível 1 está cheia. Isso resolveu
a regressão que travava o roteiro em frente ao inimigo do segundo telhado.

No disco de teste final, passaram 28 casos dirigidos e a travessia de 45.000
quadros por controles normais até STG2A. Em 5605, a SAT confirmou inimigo,
onda da espada e brilho enquanto o item saiu da tela e a vida foi de 10 para
14 HP. O teste também confirmou todos os 416 bytes do banco na VRAM. Os
artefatos estão em `build/city-pickups-20261203/`, com CUE `city-pickups-ready.cue`
e logs `pickup-replay.log` e `city-full-replay.log`. O ensaio foi no Genesis
Plus GX com BIOS US. A build de distribuição permanece no checkpoint anterior.

Para a próxima retomada do port, continua pendente o diagnóstico do Type 17
de STG1A descrito na entrada anterior à comparação de formatos.

## Correção — mapeamento físico da ação em STG1A — 3 de dezembro de 2026

- Ampliei `tools/capture_runtime_state.py` para registrar as escritas reais do
  System Card em `$2228–$2236`, incluindo PC e índice Y. O snapshot da IRQ 5
  usado antes misturava valores dos cinco slots e levou a uma hipótese errada.
- A rotina de polling do System Card em `$E49A` grava `$01` em `$222D,Y=0` ao
  pressionar PCE I e `$02` ao pressionar PCE II. No jogo, `$46E4` copia
  `$222D` para `$22`; o ramo de ação da área 4 em `$487C` testa o bit 1 de `$22`.
  Portanto PCE II aciona a sequência visual observada. A/C do Mega Drive seguem
  mapeados para essa ação.
- Reexecutei 30 updates completos do dispatcher `$42D8` com a borda `$22=$02`
  no primeiro update e `$23=$02` mantido. A sequência começa com cinco entradas
  SAT. O relatório e os quadros ficam em
  `build/stg1a-review-20261203/action-input/physical-ii-source-dispatcher.json`
  e `physical-ii-source-render/`.
- Isso fecha o mapeamento do botão em nível de código e poll; a origem continua
  sendo o save estático e não um filme de gameplay. Acerto, dano, reação de
  inimigo, execução em BIOS EU e handoff real para STG2A continuam pendentes.
  A fila após STG1A permanece STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B,
  STG4C e STG5A.

## Correção — duração da ação de STG1A área 4 — 3 de dezembro de 2026

- Branch atual: `checkpoint/2026-12-01-frames`, base `a2b4dd8`. Mantive todas
  as alterações e artefatos já existentes na árvore de trabalho; a ISO nova
  foi gravada apenas em `build/`.
- Reexecutei 30 updates do dispatcher PCE `$42D8` com uma borda PCE II de um
  update (`$22=$02`) e sem botão mantido. A rotina de polling já rastreada
  confirma PCE II→`$02`. A pose da ação permanece ativa nos updates 1–23 e
  volta no update 24. Uma segunda execução mantendo II produziu os mesmos SATs
  e estados, então a animação continua após soltar o botão. Os traces partem do
  save estático STG1A; `mcs` tem sete saves de blocos posteriores e não contém
  gameplay ativo de STG1A; `mcs+` não existe.
- `tools/pack_stg1a_action.py` agora aceita o intervalo de updates e a pasta de
  quadros. A primeira geração foi bloqueada por uma validação antiga que exigia
  linha 3 de CRAM idêntica em todas as áreas; a linha 3 da área 2 é usada por
  eventos. Corrigi a validação para empacotar a paleta da área 4, onde a ação é
  carregada. O resultado usa 12 padrões de sprite e 92 tiles, IDs 1055–1146,
  sem aumento de VRAM.
- `game/src/stage1a_action_assets.h` agora contém 23 composições; o módulo toca
  os 23 updates completos e mantém `pattern962` visível durante a sequência,
  como no SAT PCE. A comparação offline PCE↔Mega Drive cobre os 23 quadros
  (256×224 por quadro): 3.159 pixels divergentes de 1.318.912, ou 99,76% de
  igualdade exata. Os primeiros sete quadros têm 225 diferenças cada; os
  quadros 8–23 têm 99 cada, após o remapeamento candidato da paleta 8. Relatório
  e imagem em `build/stg1a-review-20261203/action-frame-audit/md/`.
- A primeira imagem comparativa ainda tinha uma grade fixa para 12 quadros.
  Ampliei o mosaico para seis linhas e confirmei que os 23 quadros visuais
  correspondem aos 23 contadores do JSON, sem divergência entre a imagem e o
  relatório numérico.
- Build EU/PAL concluído:
  `build/valis3-stage1a-action-cadence-20261203.iso`, 3.235.840 bytes.
  Compilação concluída; não foi executada porque não há BIOS Mega CD EU
  configurada. Não alterei `dist/`.

Próximo passo: localizar um inimigo STG1A ativo no runtime ou no estado de
eventos PCE, colocar a rotina `$2398`/dano ao lado da hitbox identificada e
comparar o resultado de colisão; depois verificar a saída área 4→STG2A em uma
execução Mega CD EU/PAL. Só então seguir para STG2A e os blocos seguintes na
ordem do disco.

## Continuação — sequência RUN+baixo da STG1A — 3 de dezembro de 2026

- Corrigi a leitura anterior de `$2390`: o contador avança em jogo neutro e
  chega a 43 nos updates 43–44; ele não é iniciado pela ação PCE II. Uma borda
  RUN com DOWN mantido no update 45 ativa `$2398=32`, acelera a personagem em
  2 pixels por update até o 76 e volta à movimentação normal no 77. O trace
  sem PCE II prévio e o trace pareado com PCE II tiveram o mesmo resultado.
  O port segue a direção atual; traces PCE agora confirmam +2 pixels/update à
  direita e −2 à esquerda até a parede. A sequência esquerda e o comparativo
  quadro a quadro estão documentados adiante.
- O trace de 1.027 updates do script da área 3 mantém `$2390=0` até entrar na
  área 4. Portanto o cooldown reinicia nessa transição, como implementado.
  Evidência: `build/stg1a-review-20261203/outer-loop/room2-script-1027-with-frames.json`.
- O módulo Mega Drive agora mapeia A/C à animação de PCE II (23 updates) e
  Start+Down ao dash independente (32 updates após o cooldown de 43). Start
  sozinho continua salvando/saindo. O comparativo quadro a quadro abrange 55
  quadros: 3.159 divergências em 1.318.912 pixels para PCE II (99,76% exatos)
  e 3.168 em 1.835.008 para RUN+DOWN (99,83%); total de 99,80% em 3.153.920
  pixels contra as imagens PCE geradas pelo probe. As paletas de sprite PCE 5
  e 6 coincidem com o VCE salvo. Para `pattern962`, o port usa a tabela de
  sprite em CDRAM `$A564` e a linha CRAM MD 0: 34,87% dos pixels opacos têm cor
  RGB exata com a paleta de sala existente. O VCE PCE 8 ficou zerado nos 30
  updates do probe, portanto essa origem de cor é candidata e ainda não foi
  confirmada em gameplay.
  Imagem e JSON estão em
  `build/stg1a-review-20261203/action-frame-audit/md-combined/`.
- O pack combinado tem 16 padrões, 131 entradas de quadro e 140 tiles, IDs
  1055–1194. A alocação é exclusiva da área 4, usa a CRAM do quarto de jogo e
  fica abaixo dos 2.048 padrões do VDP.
- Build EU/PAL compilado: `build/valis3-stage1a-rundown-20261203.iso`,
  3.237.888 bytes. Não foi executado porque não há BIOS Mega CD EU disponível;
  `dist/` não foi alterado.

Continuam pendentes um inimigo STG1A ativo com hitbox verificada, confirmar
overlap/HP/dano e testar a transição área 4→STG2A em runtime PAL. Depois de
fechar STG1A, seguir a ordem do disco: STG2A, STG2B, STG2C, STG3A, STG3B,
STG4A, STG4B, STG4C e STG5A.

## Continuação — aproximação do Type 17 na área 2 — 3 de dezembro de 2026

- Sem um save de gameplay ativo de STG1A, rodei o wrapper PCE `$42D8` completo
  a partir do save estático, segurando direita. No update 63, jogador e objeto
  Type 17 estavam em `(2168, 208)` no espaço do mundo.
- Repeti a aproximação com bordas sintéticas de PCE I (`$22=$01`) e PCE II
  (`$22=$02`) no update 63; também capturei PCE II no update 58. O buffer de
  entrada registrou as bordas, mas HP `$238D` permaneceu 24 e não houve mudança
  em `$243C`, estado/animação/quadro do Type 17 (0/44/101) nem SAT em relação
  ao trace sem ataque.
- Isso não confirma a identidade, a hitbox ou o comportamento de colisão do
  objeto; o probe parte de um save estático e usa entradas sintéticas. Os traces
  estão em `build/stg1a-review-20261203/area2-type17-contact/`. Ainda é preciso
  obter captura de gameplay ou isolar a rotina de colisão antes de portar dano
  e resposta de inimigo.
- Como controle, mantive direita até o update 62, soltei antes do 63 e comparei
  sem ataque, com PCE I e com PCE II. Os três traces repetem X=2168, 2169 e
  2170; HP 24; `$243C=153`; e Type 17 em estado/animação/quadro 0/44/101 nos
  updates 62–64. Arquivos `right-release-baseline.json`,
  `right-release-i-at-63.json` e `right-release-ii-at-63.json` no mesmo
  diretório. Isso continua sem validar a hitbox.
- Ajustei o sinal da velocidade horizontal retida do dash pela direção atual;
  a fricção após o dash acompanha esse sentido. Build EU/PAL concluído:
  `build/valis3-stage1a-contact-audit-pal.iso` (3.237.888 bytes). A execução em
  BIOS EU continua pendente.

## Inventário entre fases — 3 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`. O núcleo IPX mantém o
  inventário em RAM entre carregamentos. HP, MP, potência, recarga, magia,
  vidas e itens já coletados acompanham a sessão. O checkpoint em BRAM continua
  registrando a posição.
- A cidade compartilha as regras de coleta com os 11 outros módulos jogáveis.
  No fluxo da cidade para STG2A, chegaram 8 HP, 20 MP, potência 2, trovão e
  cinco vidas. Na volta de STG3A para STG2A após seis trocas, chegaram 24 HP,
  8 MP, potência 3, recarga rápida, trovão e cinco vidas.
- O teste com controles normais chegou ao chefe, completou as seis trocas e
  manteve válido o CRC do checkpoint. O ensaio de morte por contato confirmou
  o renascimento com 24 HP. Disco NTSC em
  `build/campaign-pickups-20261203/campaign-verified.cue`.
- STG3B, STG4B, STG4C e STG5A ainda aguardam módulos jogáveis. A validação de
  colisão do inimigo de STG1A e o teste em BIOS PAL seguem pendentes.
  [Detalhes do inventário e dos testes](item-power-up-comparison.md#itens-nas-demais-fases-do-sega-cd)

## Continuação — paleta do `pattern962` — 3 de dezembro de 2026

- Capturei VCE e VRAM nos updates 1, 7, 23, 24 e 30 do wrapper completo `$42D8`
  da área 4 com uma borda PCE II no update 1. A paleta VCE 8 continuou zerada;
  as paletas 5 e 6 permaneceram estáveis e coincidem palavra por palavra com a
  tabela de sprites PCE.
- O bloco de sprites PCE em CDRAM contém a paleta 8 não zerada em `$A564`. O
  packer agora a usa como candidata de cor para `pattern962`, que passa à linha
  CRAM 0 do Mega Drive. Essa linha mantém os 16 valores já usados pela sala;
  não foi preciso exceder as 64 cores nem alterar cores do mapa.
- O comparativo offline passou de 8.142 para 6.327 pixels divergentes em
  3.153.920 (99,80% exatos). O retângulo de `pattern962` cai de 132 para 99
  divergências por quadro; 34,87% de seus pixels opacos têm RGB exato contra a
  paleta MD atual. Imagem, JSON, traces e snapshots estão em
  `build/stg1a-review-20261203/action-frame-audit/`; a cor em gameplay PCE
  continua pendente porque a paleta VCE 8 não carregou durante esse probe.
- Build EU/PAL com os assets atualizados concluído:
  [valis3-stage1a-palette8-pal.iso](../build/valis3-stage1a-palette8-pal.iso)
  (3.272.704 bytes). Execução em BIOS EU continua pendente.

## Continuação — dash para a esquerda da STG1A — 3 de dezembro de 2026

- O trace PCE virou o jogador para a esquerda antes de RUN+DOWN no update 45.
  `$2398` durou 32 updates; X passou de 53 para 51 e recuou 2 pixels por
  update até a parede em X=16. A rotina retomou movimento normal no 77. Trace:
  `build/stg1a-review-20261203/action-frame-audit/left-run-down/left-facing-run-down.json`.
- O SAT PCE usa os mesmos padrões de ação do dash à direita (688, 664, 840 e
  836), com H-flip ativo. O comparativo por software cobre os 32 quadros: 99
  diferenças por quadro, todas restantes no `pattern962` provisório. Imagens e
  JSON em `build/stg1a-review-20261203/action-frame-audit/left-run-down/`.

## Continuação — filtros de colisão e varredura da sala 0 — 3 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, HEAD `a2b4dd8`. Preserve o working tree:
antes destes probes havia 817 entradas modificadas ou não rastreadas, incluindo
assets e artefatos de builds anteriores. Esta continuação acrescenta os probes
`tools/probe_stg1a_event_collision.py` e `tools/probe_stg1a_actor_pool.py`, o
trace `build/stg1a-review-20261203/collision/event-actor-contact.json`, a
captura `build/stg1a-review-20261203/actor-pool/room0-right-to-exit.json` e as
notas em `docs/stage-status.md`.

- A rotina original `$C23C` foi chamada contra Types 16, 17, 19, 20 e 22, com
  10 sobreposições sintéticas alinhadas aos centros PCE, entre contato parado e
  dash. Foi removido somente o gate global `$21 & $0C`; os flags dos atores
  foram preservados. `$23F2` vale `$D0`, `$D0`, `$50`, `$50`, `$54`; em todos,
  `$C2A7` filtra o bit `$40`, e `$C795` filtra a máscara `$41` antes do dano de
  dash. Nenhum dos 10 casos alterou HP do jogador/ator, timers ou flags ativos.
- O probe retorna 10 casos e zero alterações. O contato da área 2 testado antes
  não chegava à varredura porque `$21=$08` retorna logo no início de `$C23C`.
  O novo probe limpa esse gate para analisar os atores em isolamento; não
  identifica o inimigo real da fase.
- A varredura com RIGHT executou o `$42D8` completo por 483 updates na sala 0,
  até o índice avançar para 1 em `(752,208)`. Nenhum dos 24 slots de ator ficou
  ativo, HP permaneceu 24 e não houve leitura de CD. Trace por update em
  `build/stg1a-review-20261203/actor-pool/room0-right-to-exit.json`.

Próximo trabalho: rastrear de onde vêm os inimigos interativos de STG1A (seu
slot, tipo, classe e parâmetros de `$C23C/$C795`), aproveitando o inventário
posterior de saves e a comparação PCE↔MD por quadro. Em seguida confirmar a
transição da área 4 para STG2A em runtime Mega CD PAL. STG1A segue incompleta;
depois dela a ordem do disco é STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B,
STG4C e STG5A. Não foi feito build nesta continuação; nenhuma alteração foi
feita em `dist/`.

## Inventário na BRAM — 3 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`. O save v3 inclui a
  fase, posição e os 48 bytes de inventário no bloco de 64 bytes. O Sub CPU
  alterna os slots existentes e valida o CRC e a leitura depois da escrita.
  O título carrega o inventário ao selecionar CONTINUE. A migração de v1/v2
  usa os valores iniciais para os campos que esses formatos não gravavam.
- O primeiro ensaio emulado gravou o bloco mas travou na leitura de volta.
  A verificação passou após mover os registros temporários para a RAM do
  Sub CPU, fora da pilha do BIOS.
- O Genesis Plus GX iniciou em processo novo com BIOS US e a BRAM produzida
  pela rota de seis transições. CONTINUE recuperou STG2A em `(76,160)`, com
  potência 3, recarga rápida, trovão, 8 MP, 24 HP, cinco vidas e 13 itens já
  coletados. Alterar um byte no slot mais recente fez o jogo recuperar o
  checkpoint automático anterior em `(32,160)` com o inventário intacto.
- Menu, migração do disco v2 anterior, progressão, posição e testes do
  formato passaram. O disco de diagnóstico é
  `build/campaign-save-20261203/campaign-reboot.cue`. A BRAM e os resultados
  estão em `build/campaign-save-20261203/verified-reboot/`.
- Continua pendente o próximo trabalho de STG1A do checkpoint anterior,
  começando pelo rastreio de um inimigo interativo e pela validação de sua
  colisão. O save v3 foi validado em emulação NTSC.

## Validação do save em Mega CD europeu — 3 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`. A árvore local tem
  alterações anteriores de fases, recursos e save. Nesta rodada foram
  ajustados o verificador de reinício e o harness de emulação para exigir
  PAL e ler a BRAM europeia.
- Build nativa com `REGION=EU VIDEO=PAL` em
  `build/campaign-save-pal-20261203/campaign-save-eu-pal.cue`. O Genesis Plus
  GX usou a BIOS Model 1 europeia local e reportou 49,701 fps nos três boots.
- Após a rota de seis transições, um novo processo começou com o inventário
  inicial e, ao selecionar CONTINUE, leu `scd_E.brm` e recuperou STG2A em
  `(76,160)`, potência 3, recarga rápida, trovão, cinco vidas, 24 HP, 8 MP e
  13 itens coletados. Corromper um byte fez o jogo recuperar o checkpoint
  automático anterior em `(32,160)` com o inventário completo. Evidência em
  `build/campaign-save-pal-20261203/verified-reboot/reboot.json`.
- A transição STG1A área 4 → STG2A ficou fora deste ensaio. O próximo passo
  de STG1A continua sendo rastrear um inimigo interativo e validar a colisão.

## Saída da área 4 de STG1A e Continue em PAL — 3 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`. O ensaio reutilizou
  o disco `build/campaign-save-pal-20261203/campaign-save-eu-pal.cue` e a
  BIOS europeia Model 1. Os seis boots reportaram 49,701 fps no Genesis
  Plus GX. O código do jogo corresponde ao disco testado.
- Pela rota inteira com controle, a caixa de potência e o cristal grande
  foram coletados na primeira área, e o fogo foi coletado na quarta. A
  saída carregou STG2A em `(32,160)` e gravou o checkpoint v3 na BRAM EU.
  Um processo novo restaurou os mesmos 24 HP, 8 MP, potência 2, fogo,
  três vidas e três itens de STG1A.
- Um segundo ensaio usou uma cópia do save PAL com cinco vidas e recarga
  rápida, ajustando apenas a posição inicial para a área 4. O fogo foi
  recolhido pelo jogo. A chegada, o registro na BRAM e CONTINUE após um boot
  novo coincidiram em `(32,160)`, potência 3, recarga rápida, fogo, cinco
  vidas, 24 HP, 8 MP e 14 itens registrados. Em STG2A, caminhar até `(76,160)`
  e salvar com START permitiu restaurar também essa posição após outro boot.
- Evidência em `build/stage1a-pal-handoff-20261203/verified-handoff/handoff.json`
  e roteiro em `tools/test_stage1a_pal_handoff.py`. A saída em PAL está
  validada sob emulação. O próximo trabalho de STG1A é identificar o inimigo
  interativo e validar sua colisão.

## Combate do Type 2 em STG1A PAL — 4 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`. A área 4 do PCE
  cria o Type 2 no slot 9 em X=239. Os traces confirmam 2 HP no inimigo,
  contato de 2 HP com 90 updates de invulnerabilidade e dash de 3 pontos.
  O quadro de ativação com DOWN usa a hitbox agachada. Afastar-se da saída
  antes da transição mantém a área disponível para o encontro.
- `stage1a_combat.h` integra a colisão medida e aproxima o deslocamento do
  ator. O port usa um marcador visual original para o encontro. O teste PAL
  confirmou 24→22 HP por contato, 2→0 HP no Type 2 natural via START+DOWN e
  20→17 em um ensaio isolado para medir o dano sem saturar em zero. A rota e
  o reinício da área 4 para STG2A continuam passando.
- Disco `build/stg1a-pal-combat-20261203/stg1a-combat-verified-eu-pal.cue`.
  Evidência em `build/stg1a-pal-combat-20261203/final-damage/combat.json` e
  ensaio em `tools/test_stage1a_pal_combat.py`. O próximo ponto de combate
  em STG1A é verificar o efeito da ação PCE II e o restante da IA dos eventos.

## Continuação — arte e voo do Type 2 — 4 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`; as alterações
  preexistentes e arquivos sujos foram preservados. Para cobrir a falta de um
  filme ativo de STG1A, executei 1.300 updates completos de `$42D8` sobre o
  save estático, com RIGHT até 141, LEFT até 180 e neutro depois. O trace é
  determinístico, mas não é um filme de Mednafen.
- O Type 2 aparece no update 141, slot 9. Extraí os frames PCE 75–79:
  quatro de 32×24 e um de 32×32. O empacotador converteu os quadros em 164
  tiles para IDs 1280–1443, com dois ou três sprites transparentes sobrepostos
  por quadro. O sprite usa as linhas CRAM existentes 0–2; nenhum slot de cor
  da área 4 foi substituído. A comparação do software dá 25,32% de pixels RGB
  exatos, mas a paleta VCE 0 ao vivo no save fornecido é toda zero. As cores
  reconstruídas da tabela CDRAM seguem candidatas.
- O voo entre updates 717–927 se repetiu exatamente em 928–1138 por 211
  updates. O jogo armazena o primeiro caminho e repete esse segmento, incluindo
  o frame vazio do slot. As coordenadas X/Y Q4 são locais à câmera PCE de 512px;
  o port também reproduz os frames e a flag de contato ativo. Como a rota é
  sintética, esse playback ainda não reage dinamicamente às mudanças arbitrárias
  de posição do jogador.
- `stage1a_state.c` agora carrega e desenha as camadas dos sprites, executa o
  caminho de voo e sincroniza o HP do combate com os itens de recuperação.
  `stage1a_state_res.s` inclui o binário de tiles e a paleta da área. A versão
  EU/PAL compilou como disco completo em
  `build/valis3-stg1a-type2-20261204b.iso` (3.287.040 bytes). Essa build ainda
  não foi executada em emulador para conferir o novo visual e playback.
- Artefatos: atlas `build/stg1a-review-20261203/type2-assets/atlas.png`,
  relatório `build/stg1a-review-20261203/type2-assets/report.json` e trace
  `build/stg1a-review-20261203/actor-pool/type2-natural-encounter-1300.json`.
  Próximo passo: comparar em runtime PAL o sprite, a posição de câmera, os
  mergulhos repetidos, contato e dash. Depois verificar os efeitos PCE II, a
  IA dos demais eventos e se é possível tornar a área 3 interativa; fechar
  STG1A antes de avançar para STG2A e seguir a ordem do disco.

## Ação PCE II contra Type 2 — 4 de dezembro de 2026

- Continuei o caminho natural do PCE até o update 316, com Valis em
  `(173,720)` e o Type 2 em `(189,687.5)`. Comparei o edge PCE II (`$22=$02`)
  no update 317 com um controle neutro, por 25 updates, mantendo a mesma posição
  inicial de jogador e inimigo.
- Em ambos os casos, o inimigo ficou com 2 HP e timer de hit 0. Valis perdeu
  2 HP por contato do Type 2 (24→22) com e sem PCE II. Portanto, nesse encontro
  natural de curta distância não houve dano ou reação adicional do inimigo; isso
  não caracteriza a resposta de outros inimigos a PCE II. A flag de contato do
  Type 2 desliga no update 339 em ambas as rotas.
- Evidência em
  `build/stg1a-review-20261203/collision/type2-pce-ii-action.json` e sonda em
  `tools/probe_stg1a_type2_action.py`. Próximo passo: conferir em runtime PAL
  os tiles/camadas, posição pela câmera e ciclo do Type 2 na nova ISO. Depois,
  avaliar PCE II contra outros atores, terminar os eventos e avaliar se a área
  3 pode ter controle antes de seguir para STG2A.

## Onda do botão II contra Type 2 no PCE e em PAL — 4 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`. O ensaio anterior
  mantinha Valis voltada à esquerda com Type 2 à direita. Virar antes de
  apertar II revelou o acerto no mesmo ponto da rota. `$C41C/$C446` verificam
  a onda e `$C4F3` chama `$C795`. O timer do dash ficou em zero. O Type 2 com
  HP ajustado para 20 caiu para 17 carregado e para 18 sem carga.
- O port usa a posição da onda para desenhar e colidir, com movimento de 2 px
  por update, 7 updates no disparo rápido e 23 no carregado. O golpe usa o
  limiar de 43 updates medido no PCE. A/C preservam o papel do botão II.
- Em Genesis Plus GX com BIOS EU a 49,701 fps, passaram o disparo rápido e o
  carregado contra o inimigo normal e com HP ajustado, o disparo para o lado
  oposto, contato, dash e magia de fogo com cima+C. A passagem para STG2A e
  o Continue após reiniciar também passaram no disco da rodada.
- Disco `build/stg1a-pce-ii-pal-20261204/stg1a-pce-ii-eu-pal.cue`. Dados de
  origem em `build/stg1a-pce-ii-pal-20261204/pce-shot-geometry.json` e do
  PAL em `charged-measure/action.json` e `quick-measure/action.json` sob a
  mesma pasta. Roteiro `tools/test_stage1a_pal_pce_ii.py`. A próxima frente
  em STG1A é verificar a resposta dos demais atores e a IA de eventos.

## Captura do build atual e handoff — 4 de dezembro de 2026

- Branch `checkpoint/2026-12-01-frames`, base `a2b4dd8`. A árvore já estava
  modificada em muitas fases e havia diretórios de captura em `build/`; não
  limpar nem resetar. Os dados temporários de BIOS, core, CUE e emulação ficam
  em `build/stg1a-pal-runtime-20261204/`, fora do commit do jogo.
- O save indicado pelo usuário, em `H:\mednafen-1.32.1-win64\mcs`, contém
  STG2A (`.mc0/.mc1`), STG2C (`.mc2`), STG4A (`.mc3/.mc9`) e STG3A
  (`.mc4/.mc5`), sem STG1A. A pasta `mcs+` não existe. O save estático de
  STG1A segue como fonte dos traces; ele não é uma gravação de gameplay.
- O Mednafen local fornece os saves PCE, mas sua documentação da emulação MD
  declara Sega CD não funcional. Para o teste PAL usei o Genesis Plus GX
  nightly oficial e a BIOS europeia já disponível em
  `build/campaign-save-pal-20261203/system/bios_CD_E.bin`, MD5
  `E66FA1DC5820D254611FDCDBA0662372`.
- Copiei o `game/` atual para `build/stg1a-pal-runtime-20261204/game-current`
  e compilei com `make all REGION=EU VIDEO=PAL` na imagem Docker `megacd-build`.
  A ISO resultante tem 3.287.040 bytes e SHA-256
  `F94FA44EC300B24FDBD8AD6DE03C32E8A9CE10EE1A2D088D907C7F62C6C10413`,
  diferente da ISO `valis3-stg1a-type2-20261204b.iso` anterior. A build atual
  é a referência para o próximo teste.
- O core reportou 49,701 fps e capturou 320×240. O frame 2748 tem as linhas
  224–239 pretas. O ensaio `tools/test_stage1a_pal_combat.py` falhou na asserção
  do frame 2596: a estrutura Type 2, símbolo `$FFC000` / offset RAM `$C000`,
  permaneceu zero até o frame 2748. Repetir o teste na ISO PAL anterior com o
  mesmo core também falhou. O `verified-combat/combat.json` antigo registra o
  resultado aprovado anterior; a diferença entre core/configuração, BRAM e
  execução atual ainda não está isolada. Não declarar a nova arte ou o modo de
  240 linhas validados.
- Imagens e RAM estão em
  `build/stg1a-pal-runtime-20261204/combat-current-2/`; a ISO, os símbolos e o
  código-fonte copiado estão em `build/stg1a-pal-runtime-20261204/game-current/`.

Próxima ação: comparar os RAMs `verified-combat` e `combat-current-2` com o
mesmo BRAM original; verificar a região/room realmente restaurada, o ciclo de
input no novo core e o mapeamento de `$FFC000`; então identificar se a faixa
preta corresponde a mapa vazio ou a 224 linhas ativas. Só depois comparar o
Type 2 e a câmera quadro a quadro contra o trace PCE. Em seguida concluir
respostas dos outros atores, IA de eventos e o status de controle da área 3.
STG1A continua incompleta; preservar a ordem de campanha PCE antes de avançar.

## Publicação do progresso — 4 de dezembro de 2026

- O commit `82314348168566e080c0555a846a98dc1b09428a` reúne o código, os
  recursos de fases e os documentos de continuidade. Foi enviado com sucesso
  para `origin/checkpoint/2026-12-01-frames`; a branch local acompanha esse
  remoto.
- Esse commit é o snapshot atual do código-fonte e dos dados de port. O
  workspace ainda contém `dist/valis3_mcd.json` modificado e capturas/arquivos
  temporários não rastreados; esses arquivos foram preservados no diretório de
  trabalho e ficaram fora da publicação.
- Retomar na branch e commit acima pelo diagnóstico da captura PAL atual:
  `build/stg1a-pal-runtime-20261204/combat-current-2/`. A comparação de
  Type 2 ainda não passou; seguir o roteiro na seção “Captura do build atual e
  handoff”.

## Diagnóstico PAL após a retomada — 4 de dezembro de 2026

- O Genesis Plus GX atual e a BIOS EU reproduziram a aprovação do teste de
  combate na ISO anterior usando a BRAM de `verified-combat/standing-save/`.
  A leitura de `$FFC000` com essa mesma BRAM confirmou o ator da ISO atual
  ativo no quadro 2598, com X392 e 2 HP. O contato baixou o HP do jogador de
  24 para 22 no quadro 2748. Na ISO anterior esses eventos ocorreram nos
  quadros 2596 e 2744. O ensaio antigo espera o quadro 2596 e interpreta a
  estrutura anterior. A estrutura atual armazena X em Q4 e HP no offset `+9`.
- Os ensaios que mantiveram `$FFC000` zerado usaram outro histórico de BRAM,
  com inventário melhorado. O roteiro troca para esquerda no quadro 2597.
  Ao manter direita por 149 quadros, em vez de 117, o mesmo save ativou o
  ator no quadro 2599 da ISO atual.
- O VDP registrou `R1=$7C` e `R12=$81` nas duas ISOs, a 49,701 Hz, com
  overscan desabilitado. As linhas 224–239 pretas do quadro 2748 estão dentro
  das 240 linhas ativas. A captura aprovada anterior também tem essa faixa.
- Relatórios locais em `build/stg1a-pal-runtime-20261204/pal-probe-*/probe.json`
  e `scroll-probe-*/scroll.json`. O replay completo da ISO anterior está em
  `same-fixture-verified-iso/combat.json` na mesma pasta. SHA-256 do core:
  `3A4E4D1E342015911BDF4B3B6F724F45C687C004047320BAA6DBCD0CA01A1724`.
- A ISO atual ficou validada para o modo de vídeo e o contato do Type 2 no
  caso medido. O dash nessa ISO e a comparação visual do ator e da câmera
  quadro a quadro seguem em aberto.

## Validação PAL da fonte atual — 4 de dezembro de 2026

Esta seção substitui as pendências do diagnóstico preliminar acima. A ISO
oficial `build/valis3-stg1a-checkpoint-20261204.iso` tem 3.287.040 bytes e
SHA-256 `383DFDFB95F66312177BADE0145BADB222786EA49C0D03CCC9503F9B6BF7710E`.
O Genesis Plus GX com BIOS EU executou a 49,701 fps e capturou 320×240. Nos
registradores do VDP, `R1=$7C` confirma PAL/240 linhas e `R12=$81` confirma
H40/320 pixels. As linhas pretas 224–239 são conteúdo renderizado da área 4,
não corte do emulador.

- `tools/test_stage1a_pal_combat.py` foi corrigido para a estrutura Q4 atual e
  usa a rota que ativa Type 2 também com a BRAM aprimorada. O teste passou com
  BRAM normal e aprimorada: contato 24→22 HP, dash mata o inimigo de 2 HP, e
  o dash mede 3 pontos de dano ao elevar HP do alvo para 20. As saídas estão
  em `build/stg1a-checkout-pal-20261204/combat-current-root-{normal,upgraded}/`.
- Os seis casos `tools/test_stage1a_pal_pce_ii.py` passaram na mesma ISO:
  onda rápida/carregada (2/3 dano), ataque de costas, controle sem ataque,
  dash sem disparo e magia UP+C com custo de 4 MP. Evidências em
  `build/stg1a-checkout-pal-20261204/pceii-current-*/`.
- `tools/test_stage1a_pal_handoff.py` passou na rota nova e na campanha
  aprimorada. Ambas chegam a STG2A; Continue a frio recupera inventário e uma
  posição salva fora do spawn. Relatório em
  `build/stg1a-checkout-pal-20261204/handoff-current-20261204/handoff.json`.
- O teste visual mostra Type 2 no frame PCE 79 no runtime PAL. A imagem de
  recortes e ativos PCE/MD está em
  `build/stg1a-checkout-pal-20261204/type2-visual/type2-runtime-crops.png`.
  O bloco de paleta retail confirma todas as cores não transparentes de
  Type 2 palette 0 e toda a palette 8 usada por `pattern962`; o VCE salvo no
  estado estático permanece zero, então a transferência ao vivo ainda não foi
  capturada. A comparação entre o bloco retail e o CDRAM está em
  `build/stg1a-checkout-pal-20261204/type2-visual/palette-source-verification.json`.
  A adaptação do inimigo mantém o limite de 64 cores CRAM e compara
  25,32% dos pixels opacos exatamente à tabela de origem.
- O mapa/HUD dos quatro cômodos tem zero diferenças no comparador de tiles.
  Fundo/jogador/espaço usam 837 de 2.048 padrões do VDP. A captura final e
  relatório de combate ficam em `build/stg1a-checkout-pal-20261204/`; não
  publicar seus binários de build no lugar de `dist/`.

STG1A continua aberta. A pasta Mednafen indicada não contém save de gameplay
STG1A; os traces PCE usam a save estática com entradas sintéticas. O roster
observado contém zero atores ativos na área 1, Types 16/17 na área 2,
Types 19/20/22 no script da área 3 e o inimigo Type 2 na área 4. Só Type 2
participa do combate genérico observado. A transferência VCE ao vivo ainda
precisa de captura. O caminho observado da área 3 mantém o gate de física
ativo por 1.027 updates; preservar o auto-script até aparecer evidência PCE
de controle. Também não é possível excluir spawns alternativos sem uma save
de gameplay. Depois dessas verificações, seguir para STG2A e os demais blocos
na ordem dos setores PCE.

## HUD de STG1A: quadros PCE e estado atual — 4 de dezembro de 2026

- A pasta `H:\mednafen-1.32.1-win64\mcs` continua contendo saves de STG2A,
  STG2C, STG3A e STG4A, sem estado de gameplay STG1A. `mcs+` não existe.
- Reexecutei o inicializador PCE `$42A3` e o loop `$42D8` para os rooms 0, 1
  e 3 a partir do save estático, com entrada neutra por 30 updates e zero
  leituras de CD. Os quadros 1, 2, 10 e 30 não mostram a faixa da HUD. A
  folha de comparação está em
  `build/stg1a-checkout-pal-20261204/pce-hud-frames-contact.png`; os traces e
  imagens individuais estão em `pce-room0-hud-neutral/`,
  `pce-room1-hud-neutral/` e `pce-room4-hud-neutral/` dentro da mesma pasta.
- No room 2 (área 3), os quadros PCE 384 e 512 mostram HP/MP e relógio; o
  quadro 1027 volta sem essa faixa. O comparador reproduz todos os 1.027
  quadros contra os mapas e sprites convertidos, com zero diferenças nos
  58.892.288 pixels sobrepostos. É uma comparação de renderizadores em
  software; o relatório está em
  `build/stg1a-review-20261203/full-frames/room2/script-comparison/report.json`.
- A captura PAL da rota completa no frame 3930 termina o script e entra no
  room 3 sem HUD, de acordo com os quadros PCE amostrados para a entrada da
  área 4. A captura PAL do frame 3333 agora confirma a HUD no update 384.
  Portanto, a região BAT
  50–53 está extraída exatamente, mas a comparação estática desse recorte não
  deve ser tratada como prova de HUD permanente.

## STG1A room-2 actor replay — 4 Dec 2026

The Stage 1A area-3 script draws Types 19, 20 and 22 from the PCE SAT trace's
1,028 rows (initial row plus source updates 1–1027). Rows are packed into six
bytes and decoded on the 68000, saving 3,084 ROM bytes versus the original
uncompressed table. The trace preserves observed positions, frame IDs, frame
origins and visibility intervals. The PCE save folder supplied by the user
still has no STG1A gameplay state; the trace starts from the static state and
uses synthetic input through the original `$42D8` loop.

The late event pack contains 1,548 ROM tiles and fits the four 16-color CRAM
lines. Its weighted exact-RGB match is 74.48% over the late actor pixels. Type
22 uses VDP tiles 1109–1360, Type 19 uses 1361–1488 and Type 20 uses 1489–1520.
The frequently alternating Type 19 frames 50/51 and Type 20 frame 52 are
preloaded into map-free pattern intervals at 226–353, 630–757 and 490–521;
the generator verifies those ranges against all room-2 maps and its HUD. The
rest of the late frames stream through their active banks. Before the palette
switch, the current Type 20 frame is copied from the base event atlas into the
map-free bank 437–444, avoiding its original atlas offsets above Plane A's
tile-1536 boundary.

The current EU/PAL ISO is `build/stg1a-room2-early-type20-final-pal.iso`
(3,364,864 bytes; SHA-256
`8559DE6DFEADE6261DFEE99CC4AA84CF82E994A0340A8A6335EA1426D5470F0C`). Genesis
Plus GX ran at 49.701 fps and captured 320×240. PCE and Mega CD frames were
compared at updates 384, 512, 608–611, 696, 796 and 1020. The new bank makes
early Type 20 visible at 384/512 without corrupting Plane A; its colors still
differ from the PCE palette. Update 384 includes the HUD and update 1027 does
not. Captures after the switch are stable from update 609; update 608 still
shows one mixed-color frame. The synthetic route reaches area 4 and then STG2A
at frame 4150. Current captures are in
`build/stg1a-room2-replay-20261204/pal-early-type20-full-route-capture/`; PCE
source frames are in `pce-edge-updates/` and `pce-late-updates/`.

STG1A remains open for the transition frame, actor-aware pixel comparison, a
live PCE VCE capture, alternate spawns and evidence that area 3 ever accepts
player control. Keep the auto-script source-faithful until a PCE gameplay
capture shows a control interval; then continue through the remaining stages
in PCE disc order.

## Retomada — dash e câmera do Type 2 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `50c7556 Document STG1A H40 source bounds`.
O ISO EU/PAL oficial atual é `build/valis3-stg1a-checkpoint-20261204.iso`,
SHA-256 `383DFDFB95F66312177BADE0145BADB222786EA49C0D03CCC9503F9B6BF7710E`.
Reexecutei o teste de combate nessa ISO com BRAM normal e aprimorada: contato
reduz HP 24→22, o dash derrota o Type 2 natural de 2 HP e causa 3 de dano no
alvo diagnóstico de 20 HP. Relatórios em
`build/stg1a-checkout-pal-20261204/combat-exact-iso-rerun-normal/` e
`combat-exact-iso-rerun-upgraded/`.

Criei `tools/compare_stage1a_type2_pal.py` para amostrar a cada quadro PAL a
rota equivalente ao trace PCE. Foram comparados 482 quadros PAL (frames
2597–3078; updates PCE 141–716). X/Y mundial e pose do Type 2 coincidem em
482/482; o sprite fica visível em 481. A posição SAT do Type 2 permite inferir
a câmera efetivamente aplicada aos sprites: PCE 61–105 px, Mega Drive 38–97 px;
0/481 quadros têm câmera igual, com divergência máxima de 62 px. Exemplos:
frame PAL 2598/update PCE 142, 95 contra 96 px; frame 2629/update 180, 52
contra 68 px; frame 3007/update 631, 43 contra 105 px. A Valis fica em X=143
no alvo, enquanto o PCE percorre X=112–143; diferença máxima de tela 31 px.

O VDP mantém R1=$7C, R12=$81 e base HScroll `$BC00` em R13=$2F, mas a palavra
HScroll serializada permanece `0000` em todos os quadros. O fundo também fica
idêntico entre os frames PAL 2597 e 3007 embora a câmera PCE mude. Investigar
e corrigir a zona morta/reversão da câmera e a atualização da tabela de scroll
do VDP é a próxima ação; depois repetir a comparação na ISO candidata. Os
artefatos estão em
`build/stg1a-checkout-pal-20261204/frame-by-frame-pal-iso383df-final-20261204/`
(relatório JSON, CSV quadro a quadro e PNGs). STG1A não está fechada; manter
esta pendência antes de avançar para STG2A. O checkout ainda tem a edição
local do usuário em `dist/valis3_mcd.json`; mantê-la fora dos próximos commits.

## STG1A room-2 palette and VDP transition audit — 4 Dec 2026

The experiment that wrote PCE palette 3 into
`stage1a_room2_script_intro_pal.bin` was reverted. That resource is generated
from 13 captured colors for the ten intro sprite patches, active only at
updates 1–8. Type 19 and Type 20 use PCE source palette 5. Room-2 base palette
line 3 matches converted palette 5; the event-object report records 100% exact
source-color mapping for both actors (6,535 Type 19 pixels and 490 Type 20
pixels). The intro palette does not control the actors at updates 384/512.

The 1,027-frame, zero-mismatch software report checks maps, HUD and intro
patches; it excludes the later Type 19/20/22 replay. Its PCE image at update 384
omits the event actors, while the separate
`pce-room3-vce/frame_0384.png` includes them. That trace contains no per-frame
VCE words, and raw PCE/Genesis Plus GX RGB captures use different output
curves. Compare actor colors through their indexed palette values or normalize
the output curves before interpreting raw screenshot differences.

Before the page-flip follow-up below, the update-608 transition replaced all
1,280 Plane A cells and changed the palette in place. The PAL route showed one
mixed frame at host frame 3519 and a stable map/palette at frame 3520. Removing
display toggles and IRQ-locked BIOS map loading did not remove it. Row-DMA and
padded-map DMA experiments also failed; padding exceeded `MODULE_ROM`, while
the buffer-DMA capture had wrong map colors. Those experiments were discarded
at that point; the next section records the subsequent implementation. The
local `dist/valis3_mcd.json` edit is user-owned and stays outside checkpoint
commits.

At that checkpoint, the next task was to inspect the BIOS map/DMA path and VDP
destination changes. That investigation and the page-flip implementation are
recorded below.

## Checkpoint de retomada — STG1A VDP — 4 de dezembro de 2026

Branch atual: `checkpoint/2026-12-01-frames`. O checkpoint de código inclui
agora a troca de BAT do room 2 em buffer: o 68000 transfere o próximo mapa para
a tabela VRAM inativa, deixa Plane A/Plane B apontarem para a mesma tabela no
VBlank e combina essa troca com a paleta atrasada em um update. A build
EU/PAL está em `build/stg1a-room2-doublebuffer-pal.iso`; SHA-256
`678A1ECE35E9445ED282234158544F6ACF924BD01A32232837AE48D014140D3F`.

A rota completa de 4.200 quadros foi capturada a 49,701 fps; o frame 4150 já
mostra a STG2A após o encerramento da área 4. Para a transição do script, o
quadro PAL 3518 está no update PCE 607/mapa 5 e o quadro 3519 no update 608/
mapa 6. A comparação PCE→Genesis Plus GX foi normalizada por cor para lidar
com as curvas de saída e mascarou HUD/SAT: 39.298 de 39.936 pixels de fundo
coincidem (98,402%). A ferramenta reproduzível é
`tools/compare_stg1a_runtime_capture.py`; ela usa o RGB Mega Drive mais comum
na mesma coordenada para cada cor RGB PCE, mascara as 45 linhas superiores e
os retângulos SAT da origem, e não lê CRAM/VRAM indexados do core.

O mapa 6, os tiles e a paleta empacotados foram renderizados separadamente e
coincidem pixel a pixel com o fundo PCE nos updates 608–611: 39.936/39.936
pixels elegíveis após a mesma máscara HUD/SAT. Isso valida a conversão dos
assets do mapa. Na captura real, PCE 610 contra o frame PAL 3520 (tick 610/mapa
6) dá 38.848/39.936 (97,276%); PCE 611 contra o frame 3521 (tick 611/mapa 6)
dá 39.315/39.936 (98,445%). Os 638 pixels da troca no frame 3519 e a variação
entre capturas ainda precisam ser atribuídos a sprites, estado da paleta ou
timing antes de classificar como erro da arte de fundo. Relatórios e imagens
estão em `build/stg1a-room2-replay-20261204/comparisons/`.

Para a extensão H40, snapshots da VRAM PCE nos 23 updates de mapa mostram que
as colunas 32–39 usam somente o tile `$720`, sem pixels acesos. A faixa
adicional de 64 pixels é preta na origem e no port, então não deve receber
arte inventada. Os snapshots estão em
`build/stg1a-room2-replay-20261204/pce-script-vram-snapshots/`.

O estado Mednafen passado pelo usuário está em
`H:\mednafen-1.32.1-win64\mcs`. Ele contém outros setores, sem um save de
gameplay STG1A. O save estático de STG1A oferece mapa/HUD com paleta extraída
do CDRAM, mas sem sprites ativos. `tools/render_pce_state.py` aceita
`--palette-source valis-cdram` e overrides de scroll para esse diagnóstico.

Próximo trabalho: identificar as diferenças apenas da captura emulada usando
estado dos atores e da paleta; depois fechar controle, spawns alternativos e
paleta PCE ao vivo do STG1A. Só então avançar pelas fases restantes na ordem
do disco PCE. Preserve
`dist/valis3_mcd.json`, que tem uma edição local do usuário, e não inclua
artefatos não rastreados de `build/` no próximo commit.

## Retomada — câmera depois do hit Type 2 — 4 de dezembro de 2026

O ISO oficial `valis3-stg1a-checkpoint-20261204.iso` permanece intacto e já
passou no dash com BRAM normal/aprimorada. Em `game/src/stage1a_state.c`, a
candidata PAL separada agora usa a zona morta PCE X=112–143, inverte a
velocidade horizontal no primeiro update de entrada oposta e grava HScroll
direto no VDP. A ISO é
`build/valis3-stg1a-camera-deadzone-reversal-pal-20261204.iso`, SHA-256
`6036B8A3B041B7E25491A9A9A5726A29F502473C14768AD6E590D807A823CDAD`.

O dash foi revalidado nessa candidata: contato reduz HP 24→22; o inimigo de
2 HP é derrotado; o alvo diagnóstico perde 3 HP. Ambos os fixtures passaram
(normal no quadro 2751; aprimorado no 2752). A comparação PCE↔PAL continua com
482/482 X/Y e poses do Type 2 exatos. O scroll VDP agora varia e o fundo
desloca; a câmera fica a 1 px do PCE no update 180 e coincide no update 181.
Depois do contato, falta reproduzir o deslocamento pós-hit do PCE: no update
631, o PCE chega a câmera105/Valis screen143; o alvo fica em câmera60/screen112,
com Type 2 deslocado 45 px. O intervalo após o hit também mantém o HScroll do
alvo perto de59. Consulte o relatório/CSV em
`build/stg1a-checkout-pal-20261204/frame-by-frame-pal-camera-deadzone-reversal-r2-20261204/`.

Próxima ação: rastrear no PCE `$C23C` o deslocamento horizontal e a recuperação
após contato com Type 2; implementar esse resultado no alvo e repetir a
comparação e o teste do dash. Só fechar STG1A depois de resolver esse caminho,
capturar a paleta VCE ao vivo e documentar os limites de spawns/controle da
área 3. Preserve `dist/valis3_mcd.json` e mantenha builds e capturas em `build/`.

## Retomada — isolamento do knockback Type 2 — 4 de dezembro de 2026

O rastreio PCE de `$C728`/`$4E43` confirma que o contato normal tira 2 HP,
inicia invulnerabilidade por 90 updates e aplica velocidade horizontal Q4
`+16` ou `-16` conforme o bit de direção. O impulso fica travado por 31
updates e depois decai. No trace observado, o primeiro hit ocorre no update
317 com Valis em X=173; ela chega a X=207 no update 400, deslocamento total de
34 px. Outros hits começam nos updates 407 e 625.

A implementação experimental do impulso causa uma regressão antes do primeiro
hit: a rota PAL para de avançar o Type 2 no update PCE 142, embora o campo de
knockback permaneça zero nas capturas pós-quadro. A versão com rotina inline
foi comparada por 603 quadros PAL (2597–3199), mas só alcançou updates 141–142;
relatório em
`build/stg1a-checkout-pal-20261204/frame-by-frame-pal-knockback-camera-current-symbols-20261204/`.
Versões `noinline` com o cálculo Q4, countdown de 34 px e escrita de estado
também pararam no mesmo ponto. O candidato de 34 px tem o ISO
`build/stg1a-knockback-stackread-pal.iso`; ele não é uma build válida para
continuar o port.

O isolamento que não chama o passo de knockback avançou de update 141 a 204 em
53 quadros PAL, com X/Y e pose do Type 2 exatos em 53/53. HScroll variou; a
divergência máxima da câmera foi 4 px e da posição de tela de Valis, 3 px. O
ISO é `build/stg1a-knockback-isolated-pal.iso`, SHA-256
`F59E1631C3C60C24661B587D0A0C11B9AC8F385F916AE37E4E31E964CC4BDD9E`; relatório
em `build/stg1a-checkout-pal-20261204/frame-by-frame-pal-knockback-isolated-20261204/`.
Uma leitura sem escrita e um ajuste condicional de X sem alterar o estado do
knockback também avançaram. Nenhuma versão funcional do deslocamento pós-hit
foi mantida no código rastreado; os arquivos fonte foram restaurados ao
checkpoint `f2fbd67`.

Uma comparação A/B adicional usa um snapshot isolado de 34 px. A ISO completa
com a leitura/chamada por update no loop da sala 3
(`C1510140DCCB82290CDCAD9166D1AAACA0474D30E8557E549D4EFE061E5167EC`) congela
no update PCE 142. A variante que mantém a leitura sob `if (remaining)` também
congela no mesmo update, mesmo com o byte em zero
(`5A3BA4A42ADEC8CAB948394383977B3BB0ACBCD6D9311AE6BBEEE860C085AEF0`). Remover
apenas esse par de linhas em uma cópia de build retoma 482 quadros PAL e passa
contato/dash (`5DDA372BEF149A6E5491510D578A8EE25BD70165064D3CAE02C2A3EB53BEF624`);
as coordenadas/pose do Type 2 continuam exatas, mas a câmera ainda diverge até
45 px após o hit. A ISO de câmera `6036B8A3...CDAD` passa o dash com BRAM normal
e aprimorada. Relatórios e CSVs estão registrados em `docs/stage-status.md` e
sob `build/`; nenhuma experiência foi aplicada à fonte rastreada.

Retomada supersedida pela seção `STG1A Type 2 knockback candidate integrated`
em `docs/stage-status.md`: o disassembly está disponível no container de build,
e a causa prática foi contornada pelo perfil de impulso cronometrado e pela
remoção da dependência do bit `contact_active` para contato corporal. A fonte
integrada foi comparada por 482 amostras PAL com o trace PCE e passou o fixture
de contato/dash. O relatório ainda marca até 3 px de erro de HScroll/tela, até
5 px em X de mundo e diferença de até 3 updates na terceira colisão.

Próxima ação: capturar a paleta VCE ao vivo e resolver os limites de controle
e spawn da área 3 com evidência PCE. Depois revisar a transição pelas quatro
áreas de STG1A e seguir a ordem das fases do disco PCE. Preserve
`dist/valis3_mcd.json`, que contém uma edição local do usuário.

## Retomada — gate da área 3 — 4 de dezembro de 2026

O `$42D8` foi executado por 1.100 updates a partir do save estático STG1A,
com input neutro, RIGHT mantido e PCE II no update 1. Os três rastros mantêm
`$21` bit 2 e são idênticos em quadros, VRAM/CRAM, coordenadas, atores e
contadores. O jogador não se move nessa rota observada. O update 1027 muda o
índice de sala, mas o probe não executa o dispatcher/leitura de CD que prepara
a próxima área.

O CRAM segue byte-idêntico ao save estático, portanto a transferência VCE de
gameplay permanece sem evidência. O replay visual de update 608 contra PAL
frame 3519 dá 98,4024%; update 384 contra frame 3333 dá 55,6131% e ainda inclui
diferenças de atores anteriores à convergência observada no update 609.
Consulte `docs/stage-status.md` e `build/stg1a-review-20261204/`.

O caminho `H:\\mednafen-1.32.1-win64\\mcs` não tem save STG1A de gameplay;
aguarda-se outro arquivo/caminho para verificar spawn alternativo e cores VCE
em gameplay real. Até lá, conservar o auto-script observado e não avançar a
STG2A antes de fechar os itens de STG1A.

## Trace instrumentado do vetor — 4 de dezembro de 2026

`tools/run_full_disc.py` registrou escritas de `$F04B/$F050` em `$2208/$2209`.
No probe `build/stg1a-callback-audit-matched-20261204/`, o vetor passa por
`$433D`, `$6120`, `$4E67` e termina em `$4D3A` nos passos 17.254.759–
17.254.762 com MPR2 `$80`. Essa tentativa lê áudio da track 6 (LBA 24.427) e
setores da track 2 perto de LBA 4.770; termina em `$E3C1`, sem ACT0.

## Rota ACT0 reproduzida — 4 de dezembro de 2026

O caminho antigo foi reproduzido em
`build/stg1a-callback-audit-reproduction-20261204/` com base de 5.000.000 de
instruções e quatro pulsos RUN de 240.000 instruções nos passos pós-início
9M, 11M, 13M e 15M. O trace registra as três leituras de ACT0 na track 20:
LBA 52.450–52.473, 52.478–52.493 e 52.494–52.513.

O jogo instala `$4D3A` em `$2208/$2209` nos passos 16.306.801–16.306.804 com
MPR2 `$80`. Em `$7D41` (passo 18.711.722), restaura MPR2 para `$82` sem
atualizar o vetor. Durante o VBlank, o callback `$E86A` salta por `$4D3A` no
banco `$82`, onde `$4D41` contém `JSR $0000`; o fluxo inválido chega a `$20D8`
e para no opcode `$0B`. Ainda não há leitura do bloco STG1A (LBA 3.744–3.783).
O shim BIOS e a tabela de opcodes permanecem inalterados.

Os ensaios temporários estão em `callback-probe/` e `callback-bank-probe/` sob
essa pasta de reprodução. Redirecionar o callback para o `RTI` padrão evita o
crash, e executar a rotina original com MPR2 temporariamente em `$80` mantém
780 VBlanks sem falha; nenhum dos dois lê STG1A até 45,24M instruções. O probe
orientado pelo evento em `act0-event-probe/` detecta LBA 52.450 e aplica
Select+Run, I e II nos offsets de 1,5M, 3,5M e 5,5M; também termina em `$E3C1`
sem ler LBAs 3.744–3.783.

Portanto, corrigir só o callback não inicia a fase. Próximo passo: seguir o
comando CD-DA posterior ao ACT0 e a rotina do System Card em `$E3C1` para
encontrar a entrada que pede STG1A. Depois capturar o PCE de gameplay e
comparar quadro a quadro com a build PAL 320×240; manter STG2A bloqueada até
fechar STG1A.

## Rechecagem do boot e dos saves — 4 de dezembro de 2026

Confirmei diretamente `H:/mednafen-1.32.1-win64/mcs`: há sete estados de
STG2A, STG2C, STG3A e STG4A; o caminho irmão `mcs+` não existe. O único estado
STG1A continua sendo o snapshot estático do workspace.

O boot completo chegou a aproximadamente 65 milhões de instruções, com 1.911
VBlank IRQs e 139.865 escritas de VRAM, e leu setores de áudio perto dos LBAs
24.439 e 27.367. Não houve leitura do bloco STG1A (LBA 3.744–3.783) nem de
outro bloco STG observado. Esse probe pressionou `$04` (I+II+RUN) por apenas
30.000 instruções e depois soltou os botões; não usou o pulso calibrado de RUN
`$07` por 240.000 instruções de `tools/run_full_disc.py`. Portanto, a ausência
de leitura só vale para essa sequência.

Os dumps locais são `build/stg1a-live-vce-recheck-20261204_vram.bin` e
`build/stg1a-live-vce-recheck-20261204_cram.bin`. O CRAM tem 1.024 bytes e
SHA-256 `573B1F84A8EAD5557BE8D7A32B202DA4B01F8AED2FDBEADEA3E5B1A0891001F6`,
mas não pode ser classificado como paleta de gameplay da STG1A porque o boot
não carregou nenhum bloco de fase.

Próximo passo: retomar o boot multi-pulso que chega ao módulo ACT0 em
`docs/port-checkpoint-2026-11-15.md`; rastrear o callback `$2208/$2209` e MPR2 no
VBlank que falha, avançar até a primeira leitura STG1A e só então gravar uma
captura PCE de gameplay para comparar quadro a quadro com a build PAL 320×240.
Manter a STG2A bloqueada até revisar as quatro áreas e encontros de STG1A.

## Retomada — compactação de tiles da área 2 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`; o commit-base desta retomada era
`57a94e9`. Preserve `dist/valis3_mcd.json`, que já estava modificado pelo
usuário. Também preserve os 687 caminhos não rastreados atuais; não limpe nem
reorganize `build/`, `dist/` ou `.agents/`.

`tools/pack_stg1a_event_objects_md.py` agora compartilha chunks completos e
idênticos dos eventos da área física 2 (C `room == 1`). Os 19 quadros PCE
continuam com 116 retângulos de sprite, mas o banco caiu de 960 para 240 tiles
(720 tiles removidos por compartilhamento, de 30.720 para 7.680 bytes). Os
descritores gerados mantêm posição, tamanho, flip e linha de paleta; o runtime
carrega o banco reduzido na base 837.

A comparação de todos os 116 chunks contra o banco original passou: os bytes
de tiles, a geometria, a linha de paleta e as métricas PCE→Mega Drive por
quadro são iguais. O atlas `build/stg1a-vram-dedup-20261204/room1_frame_comparison.png`
tem o mesmo SHA-256 do atlas prévio. É comparação offline dos assets, sem
captura ao vivo da Mega CD. A VDP continua no modo PAL 320×240, com quatro
linhas de 16 cores; nenhum slot CRAM foi acrescentado.

A checagem de VRAM passa para base 0–836, eventos 837–1076, SAT `$B800`,
HScroll `$BC00` e mapas `$C000/$E000`. A área física 3 (C `room == 2`) ainda
carrega 576 tiles a partir de 1109, cruzando SAT, HScroll e Plane A; ela não
está corrigida. Não houve alteração ao BIOS shim.

Arquivos alterados para esta etapa: `tools/pack_stg1a_event_objects_md.py`,
`game/src/stage1a_event_assets.h`,
`game/res/gfx/stage1a_room1_event_tiles.bin`, `docs/stage-status.md` e este
checkpoint. O artefato da comparação e `report.json` estão na pasta `build/`
citada acima. A edição local de `dist/valis3_mcd.json` ficou fora da etapa.

Próxima ação naquela retomada: mapear a VRAM da área física 3. Essa parte agora
foi corrigida e o estado atual está registrado abaixo.

## Retomada — streaming da área 3 — 4 de dezembro de 2026

Branch checkpoint/2026-12-01-frames, sobre o commit de área 2 e deduplicação
e7f0003. Preserve a edição do usuário em dist/valis3_mcd.json e todo o conteúdo
não rastreado em build/, dist/ e .agents/. A captura e as comparações desta
etapa ficam em build/stg1a-vram-layout-20261204/.

Área 3 (C room 2): removi a transferência do atlas estático completo de 576
tiles para VRAM. stage1a_state.c agora carrega o frame ativo de Type 22 no
buffer 1109–1360, Type 19 em 1664–1791 e Type 20 em 1920–1951. Os frames
anteriores à troca de paleta usam esses buffers de forma dinâmica. A rotina de
empacotamento valida limites de 64 KiB, colisões entre buffers, SAT, HScroll e
Plane A/B; os frames rápidos residentes continuam nas regiões sem tiles de
mapa. O checker combinado passou.

O build EU/PAL rodou a 49.701 fps em 320×240. O CUE corrigido aponta para o ISO
na raiz de build/. As rotas nova e com save melhorado passaram: os itens da
área 1, o replay de 1.027 updates da área 3, entrada da área 4, handoff para
STG2A, Continue frio e restauração de save/posição. Relatório:
build/stg1a-vram-layout-20261204/pal-handoff-corrected-cue/handoff.json.

Comparação PCE→Mega CD, com crop 256×224 e máscara de HUD/SAT: update 607 para
frame PAL 3518 = 99.32%; update 608 para 3519 = 97.37%; update 610 para 3520 =
96.27%; update 611 para 3521 = 97.41%. A troca de mapa/paleta ainda tem um
quadro misto em update 608. A comparação do update 1027 dentro do replay
iniciado na área 3 não é válida para a área 4: o índice de sala muda no PCE,
mas o probe não executa o inicializador seguinte e mantém o BAT anterior.
Inicializando C room 3 separadamente, o primeiro quadro contra PAL 3930 dá
85.13%. Os painéis e JSON ficam na pasta comparisons mencionada acima.

Limites ainda abertos: não foi encontrado save Mednafen de gameplay STG1A em
mcs; as capturas derivam do snapshot estático e replay sintético. Não há captura
ao vivo de VCE/CRAM. Ainda faltam o gate de controle do jogador na área 3, os
estados fora da rota, a transição de paleta sem quadro misto e cobertura
completa da área 4. STG1A permanece aberto e STG2A não deve avançar para
revisão final antes das quatro áreas, combate e saída do stage.

Próximas ações:

1. Comparar mais updates e sprites da área 4 contra a inicialização separada
   do PCE; conferir câmera vertical, paleta e spawn.
2. Encontrar a janela de controle real na área 3 e ampliar a captura para
   estados fora da rota sintética. Não presumir que o replay automático seja
   gameplay interativo.
3. Eliminar ou caracterizar o quadro misto da troca no update 608 e validar
   as 64 cores/linhas CRAM com um estado do emulador de Mega CD.
4. Fechar as diferenças remanescentes nas quatro áreas, combate e transição de
   fase antes de voltar às próximas fases do PCE em ordem de setor.

## Auditoria do modo PAL — 4 de dezembro de 2026

No ISO do commit `ee805b9`, seis quadros de STG1A saem em 320×240, com os
registros VDP `$01=$7C`, `$0C=$81` e `$10=$01`. A CRAM tem 64 entradas e
apresenta 38 valores distintos antes da troca, 32 na troca e 41 na área 4.
Os estados no fim dos quadros 3519–3521 têm CRAM idêntica, com os dois planos
em `$C000`. A diferença visível no primeiro quadro desse intervalo ainda
precisa de uma análise do momento das escritas durante o quadro.

Na chegada a STG2A, o quadro 4150 sai em 256×224, com `$01=$64` e `$0C=$00`.
O handoff passa, mas a resolução PAL 320×240 foi confirmada somente em
STG1A nesta amostra. O relatório do emulador está em
`build/stg1a-vram-layout-20261204/vdp-register-audit/report.json`.

## Retomada — HScroll e atores da área 4 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`; commit anterior `bd9343a`, sobre
`ee805b9`; checkpoint desta etapa `10c32cf`.
Preserve a edição preexistente em `dist/valis3_mcd.json` e todo o conteúdo não
rastreado de `build/`, `dist/` e `.agents/`. Os artefatos novos desta etapa
ficam em `build/stg1a-vram-layout-20261204/`.

Na área 4 (PCE `room 3`), o scroll horizontal do VDC fica em zero durante os
289 updates amostrados, embora a câmera dos sprites chegue a X=105. Alterei
`game/src/stage1a_state.c` para deixar o HScroll em zero e continuar deslocando
os atores pela câmera. O ISO PAL usado é
`build/stg1a-area4-background-static-pal-20261204.iso`, com CUE homônimo; as
capturas são 320×240 a 49,701 fps.

O comparador recorta o alvo para 256×224, mascara HUD e sprites PCE, e normaliza
RGB pela cor Mega Drive mais comum no mesmo ponto. Com o mapeamento de tempo PAL
6:5, os pares PCE/PAL 1/2390, 175/2535, 253/2600, 265/2610, 277/2620 e 289/2630
ficam entre 99,03% e 99,34%. Os relatórios e painéis estão em
`build/stg1a-vram-layout-20261204/comparisons/`.

No PCE source replay com o mesmo input (neutro até 108, RIGHT nos updates
109–252, depois neutro), o Type 2 do slot 9 mede X=388 e 352 nos updates 253 e
289; a tela coloca Y=192 e mostra o quadro 75. A RAM Mega CD nos quadros 2600 e
2630 registra X=390 e 354, Y=192, quadro 75, HP 2 e contato ativo. Portanto,
os dois exemplos têm erro horizontal constante de +2 px. Esse replay é
sintético sobre o save PCE estático, não um filme Mednafen. Os dados pareados
estão em `build/stg1a-vram-layout-20261204/area4-scrollfix-run/actor-alignment.json`;
o trace PCE detalhado está em
`build/stg1a-vram-layout-20261204/pce-room3-pal-aligned-actors.json`.

As ferramentas PCE `probe_stg1a_outer_loop.py` e `probe_stg1a_actor_pool.py`
aceitam `--hold-events update:mask,...` para reproduzir uma sequência de input
e guardar sprites/atores na mesma cadência da comparação.

No ISO com HScroll corrigido, `tools/test_stage1a_pal_handoff.py` passou nas
rotas nova e com upgrades, saída da área 4 para STG2A, gravação do checkpoint e
Continue frio. Relatório:
`build/stg1a-area4-background-static-pal-20261204/handoff-corrected-r2/handoff.json`.
Uma primeira chamada usou por engano um `carried-save` incompatível com o
fixture de upgrades e parou na validação de entrada; a repetição com
`camera-fix-combat-upgraded-20261204/standing-save/scd_E.brm` passou.

Ainda não fechar STG1A. Próximo trabalho: conferir a câmera e ampliar os
quadros/estados da área 4, confirmar scroll vertical e cores, e comparar
visualmente a saída de fase. O teste funcional de saída/handoff está aprovado
no ISO atual. Depois fechar o gate de controle da área 3 e o quadro misto da
transição. Só então continuar as fases seguintes na ordem do PCE.

## Retomada — calibração de atores da área 4 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, retomado do commit `f4d5edd`. Preserve a
edição local em `dist/valis3_mcd.json` e os artefatos não rastreados em `build/`,
`dist/` e `.agents/`.

Calibrei o evento de RIGHT do Mega CD em dois quadros PAL antes da borda do
harness, pois a leitura de input do runtime ocorre depois do callback de VBlank.
Isso alinha o nascimento do Type 2 em `stage1a_type2` com o slot 9 do PCE. No
replay sintético de C `room 3` (neutro até update 108, RIGHT de 109 a 252), a
cadência PAL é 6:5 e o update PCE 1 corresponde ao quadro PAL 2390. Entre 34
quadros ativos, a pose coincide em 34/34; X de mundo coincide em 27/34, com
diferença Mega CD−PCE entre −1 e 0 px e média absoluta de 0,206 px. A posição
de tela do inimigo fica 1–3 px à direita em 33 amostras (média 1,242 px),
enquanto o X de tela do jogador coincide em 37/37. O X de mundo do jogador fica
1–4 px atrás, média absoluta 1,455 px. Isso aponta o resíduo visual do inimigo
na câmera, não em um erro de pose ou avanço significativo do ator.

Dados detalhados: `build/stg1a-vram-layout-20261204/area4-pce-pal-input-calibrated/actor_alignment.csv`
e `actor_alignment.json`; capturas em `.../capture/`. A diferença anterior de
+2 px em dois quadros foi causada pela borda de input não calibrada e está
superada por esta série de 34 quadros. A comparação segue baseada no snapshot
estático com input sintético; o teste de saída/handoff para STG2A continua
aprovado no ISO PAL citado acima.

## Retomada — comparação completa do trecho da área 4 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, sobre o commit `35dce38`. Preserve
`dist/valis3_mcd.json` e os artefatos já existentes em `build/`, `dist/` e
`.agents/`.

O usuário informou saves Mednafen em `H:\mednafen-1.32.1-win64\mcs`. Li os slots
`.mc0`–`.mc5` e `.mc9`: os módulos residentes são STG2A (`.mc0/.mc1`), STG2C
(`.mc2`), STG4A (`.mc3/.mc9`) e STG3A (`.mc4/.mc5`). Nenhum contém STG1A. O
irmão `mcs+` não existe. O snapshot STG1A local continua sendo
`states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1`, estático;
por isso a série abaixo usa input sintético.

Renderizei os 289 updates PCE da sala 3 (neutro até 108, RIGHT 109–252 e neutro
depois) e capturei cada quadro PAL 2390–2630 do ISO H40/PAL a 49,701 fps. O
mapeamento temporal é PCE update `1 + floor((quadro PAL − 2390) × 6/5)`, cobrindo
241 updates PCE distintos em 241 quadros PAL. No crop 256×224, com HUD e
retângulos SAT PCE mascarados e normalização de RGB por posição, o acordo por
quadro vai de 98,8058% a 99,3414%; mediana 99,2142% e média 99,1919%. O mínimo
fica no PCE 125/PAL 2494. Isso avalia alinhamento espacial do trecho, não prova
igualdade da paleta CRAM/VCE nem cobre a fase inteira/combate.

`tools/compare_stg1a_area4_pal_frames.py` gera o replay e a comparação. As 289
imagens PCE, as 241 capturas PAL, o CSV completo, o resumo e o painel estão em
`build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-r1/`.

Próximo trabalho: comparar câmera vertical e outros estados/spawns da área 4,
validar as 64 entradas CRAM com uma captura de gameplay, e comparar visualmente
a saída de fase. Depois fechar o gate de controle da área 3 e o quadro misto da
transição de paleta. Só após STG1A completo retomar as próximas fases na ordem
do disco PCE.

## Auditoria vertical da janela da área 4 — 4 de dezembro de 2026

Base publicada `2ffe3c2`. A auditoria leu as capturas e os dumps existentes.
Nos 289 updates PCE, o VDC registra scroll Y=56 e a câmera de atores registra
Y=512. O jogador permanece em Y=208 relativo à câmera. O Type 2 permanece em
Y=192 relativo à câmera nos 41 updates PCE ativos e em Y=192 nas 34 amostras
ativas da RAM do Mega CD.

Para a posição visual do jogador, nas capturas PCE/PAL 2390–2630, procurei
pixels RGB com `R >= 140`, `R >= G + 45`, `B >= G + 14` e `B >= 75`, a até
24 px do X do jogador PCE e a partir da linha 150. Em 209 dos 241 pares
havia pixels selecionados nas duas imagens. A primeira linha selecionada no
Mega CD ficou 24 px abaixo da correspondente PCE nos 209 pares. A última
ficou 23 px abaixo em 69 pares, 24 px abaixo em 137 e 25 px abaixo em 3. O
filtro não mede a pose inteira e deixa 32 pares sem resultado. A auditoria
não altera o jogo nem os arquivos de captura.

## Retomada — origem Y e gate de controle da STG1A — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`. O ajuste do runtime está no commit
`bff7d89`, sobre `3b0d8c8`. Preserve a edição local em `dist/valis3_mcd.json`
e todos os arquivos existentes em `build/`, `dist/` e `.agents/`.

Na área 4 (`room 3`), o trace PCE mede scroll VDC Y=56, câmera de atores Y=512
e jogador Y=208 em relação à câmera. A comparação visual de 241 quadros
mostrou o sprite normal 24 px abaixo no alvo, embora cenário e Type 2
permanecessem alinhados. `game/src/stage1a_state.c` agora desenha a pose normal
da personagem em `Y−56` só na área 4; o `Y−32` das outras áreas e as posições
de origem de PCE II/Type 2 não mudam.

Build usado:
`tools/build_megacd.ps1 -Region EU -Video PAL -OutputName valis3-stg1a-yalign-20261204.iso`.
A comparação está em `build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-yalign-r3/pal-comparison/`;
usou 241 quadros PAL 2390–2630 e 241 updates PCE distintos, com input
sintético RIGHT nos updates 109–252. O acordo espacial normalizado ficou em
99,0826%–99,9796% (mediana 99,7403%, média 99,7264%). A primeira linha rosa
coincide em 209/209 pares com amostra; a última fica em 0 px em 137 pares, 1 px
acima em 69 e 1 px abaixo em 3. Os 32 restantes não passam no filtro. Isso não
confirma os valores ao vivo das 64 cores VCE/CRAM. A imagem de saída/handoff
continua sem comparação visual, embora o teste funcional do handoff e Continue
frio tenha passado no ISO anterior.

Para essas capturas, o BIOS europeu validado é
`build/campaign-save-pal-20261203/system/bios_CD_E.bin`. As tentativas `r1` e
`r2` usaram por engano `system-eu-bios-probe`, cujo BIOS tem outro hash; o
Genesis Plus GX exibiu a tela de incompatibilidade regional, portanto essas
capturas não são evidência do jogo. `r3` usa o BIOS correto e mede o ISO novo.

O gate observado da área 3 também está mais bem delimitado. Em dois replays de
1.027 updates do `$42D8` desde o save estático, neutro e RIGHT mantêm `$21=$04`.
RIGHT altera o byte de velocidade assinado `$24B9` (4, 8, 12, 16 e depois 20),
mas não altera as coordenadas do jogador/câmera, SAT, estado da rota ou as seis
imagens selecionadas. Assim, a entrada chega ao campo de velocidade e o
deslocamento fica bloqueado nessa rota; isso não demonstra ausência de outras
entradas/ramificações. Dados: `build/stg1a-vram-layout-20261204/area3-control-gate-20261204/comparison.json`.

## Retomada — comparação PAL das ações da área 4 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`; código de base no commit `0aef76b`.
Preserve `dist/valis3_mcd.json` modificado e todos os artefatos existentes em
`build/`, `dist/` e `.agents/`.

Comparei em captura os 19 quadros PAL visíveis da ação PCE II com a sequência
PCE de 23 updates: o Mega CD mostra a ação nos quadros 2719–2737 e retorna à
pose normal em 2738. A cadência 6:5 prevê 19,17 quadros PAL. A esquiva RUN+DOWN
mostra atividade nos quadros 2750–2776 e retorna à pose normal em 2777: 27
quadros PAL para os 32 updates PCE (26,67 quadros previstos). Os painéis foram
gerados em `build/stg1a-vram-layout-20261204/action-pceii-yalign-r1/` e
`build/stg1a-vram-layout-20261204/action-dash-pal-yalign-r2/`.

Os pares usam a cadência de saída PAL e foram inspecionados visualmente para
ordem das poses, arco/rastros e duração. A comparação não mede VBlank interno,
pixels idênticos, posição de mundo nem valores ao vivo da VCE/CRAM. A fonte PCE
continua o save estático local com input sintético; os saves Mednafen informados
não contêm STG1A.

Próximo: isolar o intervalo de saída e handoff da área 4, cobrir outros estados
do Type 2 e fazer uma captura VCE/CRAM durante gameplay. Manter abertos o quadro
misto de paleta, starts alternativos/controle da área 3 e qualquer estado fora
da rota medida. Fechar as quatro áreas, combate e saída da STG1A antes de revisar
STG2A; depois seguir a ordem do disco PCE: STG2A, STG2B, STG2C, STG3A, STG3B,
STG4A, STG4B, STG4C e STG5A.

## Retomada — quadro a quadro da saída da área 4 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, retomada sobre `e47e4b5`. Preserve a
edição local em `dist/valis3_mcd.json` e todos os artefatos existentes em
`build/`, `dist/` e `.agents/`.

O PCE alcança a condição de saída em X≥242 no update 143 e chama `$E3C4` no
update 238, após 95 updates. Como esse último update já executa o carregador de
CD, comparei apenas os updates renderizáveis 1–237 com PAL 2390–2587: 198 pares,
com média normalizada de 99,5778% e mediana 99,7093%. O evento RIGHT do alvo foi
antecipado para PAL 2388; o jogo o consome em PAL 2390.

Na execução limpa, o módulo passa de STG1A para STG2A em PAL 2602, equivalente
pela cadência 6:5 ao update PCE 255 (17 updates após `$E3C4`). O alvo ainda
desenha a área 4 no quadro 2602; há transição até PAL 2625, preto em 2626–2641,
imagem intermediária sem HUD/personagem em 2642–2654, personagem e HUD
em 2655 e inimigos em 2670. A sequência PAL 2635–2699 mostra a
personagem avançando em STG2A enquanto RIGHT está ativo. Painéis e registro:
`build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r2/` e
`build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r3/`.

O handoff funcional está confirmado até gameplay em STG2A, mas a equivalência
visual depois do ponto de transferência continua aberta porque não há render PCE
STG1A válido após o update 238. Outros spawns/estados do Type 2, captura VCE/CRAM
em gameplay, quadro misto de paleta e starts alternativos da área 3 também seguem
abertos. STG2A continua fora de revisão final até fechar STG1A.

## Retomada — movimento e custo do checkpoint no handoff — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, sobre `6c14f95`. Preserve a edição local
em `dist/valis3_mcd.json` e todos os artefatos existentes em `build/`, `dist/`
e `.agents/`.

No rastreamento de 198 imagens PAL, a borda rosa do jogador fica 1–4 px antes
da coordenada de tela PCE `world_x−camera_x` (média −2,197 px; a borda depende da
pose). No update PCE 143 / PAL 2509, o PCE chega a X=242 e o alvo permanece na
mesma posição de câmera. A medição visual não aponta início lento do movimento
como origem dos 17 updates até a alteração do módulo. Resumo e pares:
`build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/`.

A diferença temporal coincide com a gravação síncrona que precede a troca do
módulo. `engine_transition_scene` salva a posição; `engine_write_checkpoint`
envia seis blocos de inventário de 8 bytes por `CMD_STAGE_INVENTORY` e depois
`CMD_WRITE_POSITION`. O Sub CPU grava e relê a BRAM para validar o checkpoint;
só então a função atribui `next_module`. O ponto PCE equivalente ao update 238
cai por volta de PAL 2588, e o módulo muda em PAL 2602 (equivalente ao update
255). Os 17 updates ficam nesse trecho de save/verificação. A causa provável
está localizada no handoff, embora o tempo de cada comando ainda não tenha sido
instrumentado. A saída PCE após o update 238 não tem imagem STG1A válida, então
continua sem comparação visual correspondente durante o carregador.

O Genesis Plus GX informa 320×240 de PAL 2390 a 2625, 256×240 em PAL 2626 e
256×224 desde PAL 2627, incluindo o primeiro quadro jogável de STG2A em PAL
2655. O próximo estágio precisa mudar para H40 320×240 antes da revisão final,
e validar seus tiles/layout nessa geometria. `video-geometry-ranges.json` e os
painéis em geometria nativa ficam na pasta `area4-exit-followup-calibrated-r4`.

Próximo: cobrir outros spawns/estados do Type 2, obter uma captura de gameplay
com as 64 cores VCE/CRAM, resolver o quadro misto de paleta e investigar starts
alternativos da área 3. Fechar STG1A antes de revisar STG2A; seguir depois a
ordem PCE STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C e STG5A.

## Retomada — orçamento de cores PAL — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, sobre `0332712`. Preserve a edição local
em `dist/valis3_mcd.json` e todos os artefatos em `build/`, `dist/` e `.agents/`.

Nos PNGs PAL diretos da área 4, PAL 2390–2602 em 320×240, contei 28–32 cores
RGB distintas por quadro. Na abertura de STG2A, PAL 2655–2699 em 256×224, contei
45–52. O PAL 2654 ainda mostra só o cenário, com 15 cores. Todos os quadros
medidos ficam abaixo do orçamento de 64. A auditoria VDP já existente mede 41
palavras CRAM distintas/52 entradas não zero na área 4 (PAL 3930) e 55/59 em
STG2A (PAL 4150). Dados em
`build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/pal-visible-color-counts.json`
e `build/stg1a-vram-layout-20261204/vdp-register-audit/report.json`.

O estado PCE STG1A disponível segue estático: 512 palavras VCE, 37 distintas e
44 não zero; as linhas 5 e 6 estão zeradas. A tentativa de rechecagem do disco
não leu setores de STG1A. Portanto, a captura alvo verifica o limite de cores
renderizadas nas janelas medidas, mas falta cotejar os valores com VCE PCE
durante gameplay e cobrir outras poses/estados.

Próximo: fechar outros spawns/estados Type 2, quadro misto de paleta e entradas
alternativas da área 3; capturar VCE PCE quando houver gameplay STG1A confiável.
Ao iniciar a revisão de STG2A após fechar STG1A, mudar sua saída atual H32
256×224 para H40 320×240 e validar tiles, mapas e orçamento CRAM nessa janela.

## Retomada — page flip da sala 2 e resíduo visual — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `0fd31b7`. Preserve a edição
local em `dist/valis3_mcd.json` e os materiais preexistentes não rastreados em
`build/`, `dist/`, `.agents/` e demais pastas. O build double buffer atual e as
capturas PCE/PAL seguem em `build/`; não os inclua nos commits de documentação.

Retomei os quadros do ISO atual que troca a BAT da sala 2 por page flip. Os
pares PCE 608–611 / PAL 3519–3522 dão, respectivamente, 39.298/39.936
(98,4024%), 39.372/39.936 (98,5877%), 39.588/39.936 (99,1286%) e
39.586/39.936 (99,1236%). Os pares comparam o recorte comum 256×224; a imagem
PAL é 320×240. O comparador mascara as 45 linhas superiores do HUD e retângulos
SAT do PCE, normaliza cada RGB PCE pelo RGB Mega Drive mais frequente na mesma
posição e **não** mascara atores do Mega CD nem compara índices CRAM. Portanto,
os 638 pixels divergentes no quadro de transição e cerca de 350 nos quadros
seguintes ainda podem vir de ator, posição de quadro ou paleta; não são uma
medida isolada do fundo.

O alinhamento dos pares usa a cadência de saída 6:5. O contador PAL passa do
tick 608 no frame 3519 ao tick 610 no frame 3520; assim, os pares sequenciais
não têm necessariamente o mesmo número de update interno, e a fase temporal
continua sendo uma hipótese para parte do resíduo.

O render independente dos assets empacotados (mapa 6, tiles e paleta) continua
pixel-exato nos 39.936 pixels elegíveis dos updates 608–611. A auditoria VDP de
fim de quadro registra `$E000`/CRAM antiga no PAL 3518 e `$C000`/mesma CRAM nos
quadros 3519–3521 (32 palavras distintas, 42 entradas não zero). Isso elimina
o estado parcialmente trocado no fim dos quadros amostrados, mas não testa
efeitos no meio da varredura. O dump VCE do replay PCE permanece estático e não
comprova a paleta de gameplay. Os relatórios atuais ficam em
`build/stg1a-vram-layout-20261204/area2-pal-transition-r1/`; os quadros PAL em
`build/stg1a-room2-doublebuffer-route/` e as fontes PCE em
`build/stg1a-room2-replay-20261204/pce-edge-updates/`. Os resultados antigos de
97,276% e 98,445% usaram uma rota PAL obsoleta; não os usar para avaliar este
build. O status correspondente foi atualizado em `docs/stage-status.md`.

A edição rastreada preexistente em `dist/valis3_mcd.json` e os muitos arquivos
locais não rastreados permanecem intocados. Neste checkpoint, só os dois
documentos de progresso devem entrar no commit.

Próximo: separar o resíduo de 350 pixels nas capturas estáveis, comparando
regiões com atores mascarados e posições/poses do SAT alvo contra a referência
PCE; em seguida cobrir os outros spawns Type 2 e os inícios/controles
alternativos da área 3. Continuam abertos a captura de gameplay VCE/CRAM e a
comparação quadro a quadro da saída da área 4. Fechar STG1A antes de revisar
STG2A; seguir a ordem PCE STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B,
STG4C e STG5A. Quando STG2A entrar em revisão, atualizar H32 256×224 para H40
320×240 e revalidar mapas, tiles e orçamento das 64 cores.

## Retomada — localizar resíduo visual da sala 2 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `3c4bedf`. Preserve o arquivo
rastreado modificado `dist/valis3_mcd.json` e todos os artefatos preexistentes
em `build/`, `dist/`, `.agents/` e demais pastas. A análise abaixo foi salva em
`build/stg1a-vram-layout-20261204/area2-pal-transition-r1/`; não inclua esses
arquivos gerados no commit de checkpoint.

Dois replays determinísticos do ISO atual produziram PNGs, SAT, VRAM, CRAM,
VSRAM, registradores e RAM byte idênticos nos quadros PAL 3518–3522. O PNG
antigo PAL 3520 diverge em 2.200 pixels RGB das duas recapturas e não mostra
dois grupos de janelas; descarte sua pontuação antiga de 98,5877%. Com a mesma
máscara PCE, os pares 608–611 ficam em 98,4024%, 99,1161%, 99,1286% e 99,1236%.
Com a união dos SATs PCE e Mega Drive serializado, ficam em 99,0277%, 99,0800%,
99,0930% e 99,0878%.

No update PCE 611/PAL 3522, 287 dos 350 erros restantes ficam em x=192–255,
y=160–223, longe dos SATs. O alvo mostra mapa 6 em `$C000`; as 1.280 entradas
do mapa coincidem com o asset, e os 112 tiles ativos (3.584 bytes) coincidem
após decodificar a ordem de palavras VDP. Todos os sprites ligados à SAT acabam
em x=184. Portanto, a diferença restante vem da paleta/fundo. A decodificação
por pixel encontra 222 pares `#240048`→`#200041` e 128 `#DADADA`→preto. Esses
128 pixels usam cor 10 de tile na CRAM 58 (linha 3, cor 10), cujo valor ativo é
zero; a paleta late empacotada espera GPGX `0x1B6`.

O dry-run conseguiu distribuir os 120 pares tile/paleta pós-flip em três linhas
de fundo com 16 cores em cada, deixando a quarta linha para sprites. Ainda não
foi integrado nem comparado no emulador. Próximo passo: alterar o packer e a
paleta late para reservar a linha 3, reconstruir/reproduzir o ISO e conferir o
fundo e os sprites nos frames 3519–3522. Não marque STG1A completo: seguem
abertos a VCE PCE ao vivo, os outros spawns/eventos da sala 2, os controles da
área 3 e a cobertura integral da área 4. Depois, seguir a ordem PCE STG2A,
STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C e STG5A, validando a saída H40
320×240 e o limite de 64 cores em cada etapa.

## Retomada — corrigir fundo da sala 2 da STG1A — 4 de dezembro de 2026

Trabalho na branch `checkpoint/2026-12-01-frames`, após o checkpoint de
resíduo visual. Preserve `dist/valis3_mcd.json`, os arquivos não rastreados
preexistentes e todos os diagnósticos de `build/`. Os novos quadros e relatórios
estão em `build/stg1a-vram-layout-20261204/area2-pal-transition-r1/three-bg-lines-r1/`.

O packer agora aloca o fundo pós-flip da sala 2 em três linhas CRAM, com 16
cores em cada, e reserva a linha 3 para sprites. Isso exige 115 tiles ativos
(3.680 bytes), sem quantização. A build EU/PAL
`build/stg1a-room2-three-bg-lines-pal.iso` tem SHA-256
`DD024DD5F77314A3FBF59958872909AB06F40215843F73D01909057688B8A5CD`.
No replay GPGX a 49,701 fps, o mapa 6 em `$C000` coincide nas 1.280 entradas e
os 3.680 bytes de tiles coincidem depois de decodificar a ordem de palavras da
VDP. Excluindo HUD e retângulos SAT dos dois sistemas, os pares PCE 608–611 / PAL
3519–3522 pontuam 100% (38.368/38.368; 37.744/37.744; 37.744/37.744;
37.712/37.712). Isso fecha o resíduo do fundo medido nesses quatro quadros.

Não marque STG1A como completa. A cache de paleta capturada no PAL 3522 coincide
com a paleta tardia apenas até CRAM 50; os índices 51–63 permanecem com valores
anteriores, deixando incompleta a linha 3 de atores. O estado PCE ainda é
estático e a rota usa inputs sintéticos. Próximo: rastrear por que o upload
tardio não atualiza as 13 entradas, validar cores e atores ao vivo, capturar a
VCE de gameplay e cobrir os demais spawns/eventos da sala 2, controles da área
3 e área 4 completa. Depois de STG1A, seguir a ordem PCE STG2A, STG2B, STG2C,
STG3A, STG3B, STG4A, STG4B, STG4C e STG5A. Cada fase deve ser revista em H40
320×240 e até 64 cores simultâneas.

## Retomada — marcador direto da paleta da sala 2 — 4 de dezembro de 2026

O ISO de diagnóstico `stg1a-room2-palette-marker.iso` foi reproduzido pelo CUE
correspondente, e o `STAGE1A.MMD` extraído contém a escrita direta de teste no
índice 63 após o caminho do mapa 6. Removi a instrumentação temporária do
`stage1a_state.c`. No PAL 3522, a RAM mostra mapa 6, tick 613, cache BIOS[63]
`0x01B6` e flag de cópia VBlank já limpa. Um controle existente da STG2C confirma
que o mesmo endereço aceita escritas diretas (`0x0AAA`), mas este marcador não
separa se a condição do switch foi executada ou se outro caminho sobrescreveu o
valor depois. A paleta dos atores segue pendente; o fundo de três linhas mantém
a comparação de 100% nos PCE 608–611 / PAL 3519–3522.

Próximo: gerar nova captura diagnóstica com mapa de símbolos do mesmo build e
examinar RAM em torno do update 608; comparar CRAM e pixels dos atores com
evidência de gameplay do Mednafen. Continuam abertos os demais spawns/eventos da
sala 2, controles da área 3, cobertura integral da área 4 e VCE PCE ao vivo.

## Retomada — CRAM da saída da área 4 e retorno do controle — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `d0ab832`. Resultados e scripts
de captura em `build/stg1a-vram-layout-20261204/exit-control-audit-20261204-r1/`.
Preservar `dist/valis3_mcd.json` e os artefatos locais existentes.

Saída da área 4. Recapturei o ISO `valis3-stg1a-yalign-20261204.iso` (SHA-256
`5d417c316a11c041b4bec3f149dc7500e9da6721526a908c595e674385411c9e`) com
Genesis Plus GX 49,701 fps. A cópia privada da BRAM usou o registro STG1A
anterior, sequência 2, posição `$9820,208`. RIGHT inicia no PAL 2388. Os
198 quadros PAL 2390–2587 foram idênticos à captura usada para comparar os
updates PCE até 237. No PCE, a transferência no 238 encerra a janela válida.

Os 310 snapshots PAL 2390–2699 incluem todas as 64 entradas CRAM, decodificadas
no formato serializado GPGX. Do PAL 2390 ao 2635, elas coincidem com o asset
`stage1a_room3_type2_pal.bin`. São 47 valores distintos, 59 entradas não zero
e 28–32 cores RGB visíveis enquanto o módulo ainda é STG1A. PAL 2600 troca o
módulo com quadro misto. PAL 2623 é preto em 256×240. PAL 2624–2635 mostra o
cenário seguinte em 256×224 com a paleta anterior. PAL 2636 muda 49 entradas
para a nova CRAM (55 valores distintos). A personagem e o HUD aparecem em
2637, e os inimigos em 2652. Na captura anterior, o módulo muda em 2602, a
personagem e o HUD aparecem em 2655 e os inimigos em 2670. A causa
da variação e a equivalência com a VCE PCE de gameplay continuam abertas.

Controle da área 3. Quatro replays PCE comparam neutro e RIGHT, com e sem o
inicializador da próxima sala após o update 1027. Só trocar o ID de sala
nesse update deixa `$21=$04` e nenhuma posição diverge até 1050. Na rota
diagnóstica, o inicializador chega a `$CE9E`, zera `$21` e restaura X=32.
RIGHT altera `$24B9` já no 1028, primeiro update da próxima sala, e desloca
um pixel no 1031, quarto update da área 4. No ISO
`stg1a-room2-three-bg-lines-pal.iso`, o script chega a 1027 no PAL 3867.
A personagem reaparece no PAL 3870 e o primeiro X diferente do neutro é o
3873 (SAT X=25 contra 24). Isso localiza o retorno de movimento na entrada
da área 4 para as rotas medidas.

Continuam em aberto a VCE PCE de gameplay e as rotas alternativas da área 3.
Para o handoff, o próximo diagnóstico é medir por que a camada de fundo da
STG2A fica visível antes de a nova CRAM entrar e o que muda a duração do
carregamento entre essas duas capturas.

### 4 de dezembro de 2026 — botão II contra os atores de roteiro da STG1A

Base `d0ab832`. A rotina PCE `$C41C` usa 16 slots por padrão e 24 com
`$21 & $80`. O filtro `$C428` ignora `$23F2 & $40` antes da sobreposição em
`$C446`. Os atores Type 16/17 da área 2 e Type 19/20/22 da área 3 têm essa
classe e aparecem nos slots 21–23. Na rota de espera, Type 16 vira Type 18
no update 216, com classe `$40`. O probe reproduz `$42D8` a partir do
save estático e alinha uma onda carregada do botão II com os centros PCE.
A varredura ampliada é uma segunda rodada diagnóstica, com os atores intactos.
Os seis tipos passaram por `$C428` e foram descartados antes da sobreposição. O
Type 2 caiu de 2 para 0 HP nas duas classes observadas. Os replays do PCE com e
sem II coincidiram nas áreas 1–3. O dano da onda no port continua restrito ao
Type 2, único alvo confirmado nas rotas testadas.

Build de teste `build/stg1a-actor-action-pal-20261204/stg1a-actor-action-eu-pal.cue`,
ISO SHA-256 `09c9824db5b0eded4cfb290e498de00650cf903212ceb326667489b589f54f7b`.
Genesis Plus GX com BIOS europeia, 49,701 Hz. Com e sem A/C, bateram 9 quadros
por área nas áreas 2 e 3, os estados dos cinco atores implementados e o HP da
personagem. A espera na área 2 cobre a janela do Type 18 no PCE. A transformação
visual ainda está em aberto no port. Na área 4, o Type 2 de diagnóstico
caiu de 20 para 17 HP no PAL 2742. O handoff para STG2A passou no mesmo build,
incluindo Continue a frio na posição `[76, 160]`.

Ferramentas `tools/probe_stg1a_wave_targets.py` e
`tools/test_stage1a_pal_event_actions.py`. Os relatórios PCE, PAL e do controle
Type 2 ficam em `build/stg1a-actor-action-pal-20261204`. A alteração anterior
do usuário em `dist/valis3_mcd.json` fica no checkout.

## Retomada — VRAM e quadro a quadro da área 2 — 4 de dezembro de 2026

A deduplicação de `e7f0003` manteve o banco de eventos da área 2 em tiles
837–1076. Adicionei uma proteção de compilação para impedir que o banco
invada os padrões base ou a SAT em `$B800`. Recompilei em EU/PAL a partir
de `22f68c5`. A build com a proteção repetiu os 260 PNGs e os registros VDP
da primeira captura sem diferenças.

Em `build/stg1a-area2-pal-frames-20261204-r1/`, `comparison.csv` registra 200
pares. São os quadros PAL 2386–2585 e os updates PCE 1–240, amostrados pela
cadência 6:5. No recorte comum 256×224, excluído o HUD, o fundo tem 100% de
acordo após normalização RGB, a região de sprites tem 59,96% e o recorte
completo tem 94,41%. O alvo foi capturado em 320×240 a 49,701 fps. As 64
entradas da CRAM conferem com a paleta empacotada. A tela usa entre 26 e 34
cores RGB nos quadros avaliados. O replay PCE parte do save estático.

O resíduo visual da área 2 está nas regiões de sprites. O trace PCE muda o
objeto 22 de Type 16 para Type 18 no update 216. A paleta da VCE em gameplay
continua em aberto. Os artefatos e scripts locais ficam em `build/`.

## Retomada — pilha e cache de paleta da STG1A — 4 de dezembro de 2026

A anotação anterior sobre o marcador direto foi superada pela causa confirmada:
o stack do 68000 começava em `$FFFD00` e invadia a cache de paleta da BIOS em
`$FFFB80–$FFFC00` durante o desenho dos eventos da área 2. Isso sobrescrevia
os índices 51–63 depois de o upload da paleta terminar.

`game/makefile` seleciona agora `stage1a_init.s`. Essa inicialização executa
`BASIC_INIT`, salva o SP recebido, troca para `$FFF500` na RAM reservada ao
módulo durante `main` e restaura o SP ao retornar. Build EU/PAL:
`build/stg1a-room2-safe-stack-pal.iso`, SHA-256
`DDD8CE42E89B7459A71D9DE87E75929F420EAF4CDEAA211B56C33AD74FB853A1`.

O replay chegou ao PAL 4100 a 49,701 Hz. Nos quadros 3518–3522, todas as 64
palavras em `$FFFB80` conferem com `stage1a_room2_script_pal_late.bin`. As
capturas são 320×240, com 44–47 cores RGB por quadro. A comparação de fundo
com o PCE, após remover HUD e regiões SAT de ambos os sistemas, ficou em
100% para updates 608–611 contra PAL 3519–3522: 38.368/38.368, 37.744/37.744,
37.744/37.744 e 37.712/37.712. Relatório de comparação:
`build/stg1a-room2-safe-stack-pal-comparison-r3/`; capturas:
`build/stg1a-room2-safe-stack-pal-replay-r2/`. O estado VDP foi serializado no
mesmo replay em `build/stg1a-room2-safe-stack-pal-vdp-r1/vdp-snapshots.json`.

O replay PCE segue baseado em estado estático; a VCE ao vivo não foi comparada.
Permanecem a análise visual e de comportamento dos demais atores da sala 2,
os controles da área 3 e a cobertura integral da área 4. Depois de concluir
STG1A, continuar na ordem do PCE: STG2A, STG2B, STG2C, STG3A, STG3B, STG4A,
STG4B, STG4C e STG5A, validando H40 320×240 e até 64 cores simultâneas.

## Retomada — transformação Type 18 na área 2 da STG1A — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `574ebfe`. O Type 16 vira Type 18
no update PCE 216 da rota de espera. O Type 17 deixa a SAT no mesmo update.
O Type 18 repete os quadros 52–59 a cada 16 updates, cai com aceleração até
2,5 px/update e sai da SAT a partir do 283. Seu estado congela no 334.
O port restaura o estado inicial dos dois atores ao carregar a área 2.
O roteiro permanece fora da seleção de alvos da onda; o Type 2 recebe dano
normalmente na área 4.

O packer acrescenta 64 tiles (1077–1140) e reserva as três cores do Type 18
que faltavam na linha 3. Elas usam os índices 59–61 depois da troca. O offset
do recurso da paleta é em bytes para a BIOS europeia. O primeiro envio do
banco ampliado cruzava `$220000` e corrompia o fim dos padrões. A divisão do
DMA em dois envios produziu os 304 tiles intactos nos snapshots do VDP.

Build EU/PAL `build/stg1a-type18-eu-pal-20261204/stg1a-type18-eu-pal.cue`,
ISO SHA-256 `d4f1f55c81372f91906c52be89c3a1df78ae40bed9077bc7916ad61350637d85`.
O teste a 49,701 Hz marcou a troca lógica no PAL 2564 e o primeiro frame
visível no 2565. Os 64 pixels opacos desse frame conferem com os tiles e a
CRAM após quantização RGB. O último frame visível é o PAL 2620. Nove pulsos
de A/C na área 2 renderizaram os mesmos 38 PNGs do controle. Os 128 estados
amostrados também bateram. O controle da área 4 confirma dano 3 no Type 2.
Handoff STG2A e Continue a frio passaram. Os relatórios ficam nos diretórios
`pal-event-test-final`, `vdp-check-final`, `type2-final` e `handoff-final`
dentro da pasta do build. `dist/valis3_mcd.json` contém a edição preexistente.

Para retomar a comparação visual da área 2, usar esse CUE e os estados do
VDP e reexecutar a comparação anterior por região SAT até o update 240. O
timing acima usa o save estático do PCE e a rota de espera, com alvo EU/PAL
emulado.

## Retomada — revisão quadro a quadro da área 2 até o update 240 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `574ebfe` com a transformação
Type 18 do checkpoint anterior. Em `build/stg1a-area2-compare-20261204`, a
referência PCE renderiza os 240 updates da espera, corrigindo a ordem das
metades de 8 px na VRAM e a composição de sprites parcialmente fora da tela.
Alinhei o primeiro Type 17 ao update 1 e usei a cadência 6:5 para os 200 pares.
A janela da build corrigida vai do PAL 2388 ao 2587.

Ajustei a âncora visual de Valis em −8 X e −24 Y na área 2. Os 117.000 pixels
de Valis bateram. A seleção por índice das quatro linhas de CRAM corrige os
tons dominantes do Type 16 e melhora a fidelidade de suas cores no atlas de
68,03% para 84,69%. A carga observada fica em até 304 px e 13 sprites por
linha graças ao recorte das camadas e à remoção das peças vazias de Valis.
Os 393 tiles dos eventos e os 64 valores de CRAM conferiram no replay.

Coincidência 3-bit no recorte comum 256×224 de 97,03% para 99,37%. Nas regiões
SAT normalizadas, de 82,35% para 97,73%, com fundo a 100%. Os 21 quadros PAL
com Type 18 produziram 1.289/1.289 pixels opacos coincidentes. O Type 18
entra na lógica no PAL 2566 e aparece no 2567. Os resíduos de cor dos Types
16/17 estão em `verified/residual-colors.json`. A troca de slots livres que
melhor favorecia o Type 16 piorava a representação do Type 17, por isso foi
mantida a distribuição compartilhada já validada.

`stg1a-area2-visuais-eu-pal.cue`, ISO SHA-256
`bd53ced1c6d0652a10bf8db99fcd76688392b77ac6c8e88eaaec6137a4a6a08e`.
Genesis Plus GX EU/PAL a 49,701 Hz. Passaram A/C durante a transformação e
o handoff com Continue a frio, em `pal-event-test.log` e `handoff.log`.
Na área 4, o primeiro replay de medida ficou aquém do gatilho de aparição
do Type 2. Após realinhar os comandos em +2 quadros PAL por causa do tempo
de carga, as 56 amostras coincidiram com a build anterior. A onda tirou 3 HP
no PAL 2744. O teste aceita `--gameplay-frame-offset 2` para esse CUE.
Os CSVs, JSONs e as capturas comparam os diretórios `baseline` e `verified`.
O replay do PCE parte do save estático com os dados de paleta do programa.

Na próxima revisão visual, estender a medição à rota em movimento da área 2
e usar a tabela de resíduos para avaliar a paleta em capturas ao vivo do PCE.

## Retomada — Valis em movimento e paleta dos eventos da área 2 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `574ebfe` com as mudanças locais
dos checkpoints anteriores. Captura em `build/stg1a-area2-movimento-20261204`.
PCE com alternância RIGHT/LEFT nos updates 13, 68, 128 e 195 e câmera fixa.
A calibração da inversão em `$24B9` preserva os passos de 4 perto do repouso
na área 2, conforme o probe PCE `pce-reversal.json`. A coordenada X de Valis
confere nos 200 quadros PAL, de 2386 a 2585, contra os updates 1–240 do PCE.

O packer calcula os índices visíveis da composição H40. Plane A cobre o HUD
de Plane B durante a área 2 e libera a linha 1 do CRAM. O Type 16 ocupa essa
linha. O Type 17 usa as linhas 0, 2 e 3 com mapeamento exato. Após a troca,
o Type 18 continua na linha 3. Os recursos da área passaram de 393 para 222
tiles. Os snapshots confirmam todos os tiles, a CRAM e o pico do SAT de 144
pixels e seis sprites por linha no percurso capturado.

Pixels opacos quantizados no PAL. Type 16 311.949/311.949, Type 17
88.462/88.462 e Type 18 1.289/1.289. Na transformação no update 216, Valis
estava em X=68 e continuou para a esquerda. A imagem mostra o Type 18 no
PAL 2565. A comparação completa 256×224 passou de 98,19% a 99,36%. Os 72.909
pixels residuais ficam todos dentro dos limites SAT de Valis.

Build `stg1a-area2-movimento-eu-pal.cue`, ISO SHA-256
`c000c970fe9bc2caa96c56f668878d21d94a1109eecd026983c0f5de3e4bac14`.
Genesis Plus GX com BIOS EU, 49,701 Hz e 320×240. Com e sem A/C durante a
rota em movimento, os 200 PNGs e estados de VDP são iguais. Os testes de
eventos e do handoff STG2A com Continue a frio também passaram. A edição
anterior em `dist/valis3_mcd.json` continua no checkout.

Para a próxima revisão visual da área 2, usar os pares do CSV para confrontar
os quadros de caminhada de Valis com a sequência PCE. Os atores de roteiro
já passaram a comparação de cores na rota medida.

## Retomada — sequência e posição dos passos de Valis na área 2 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `574ebfe` com as alterações
locais anteriores. O código PCE usa as poses `44, 45, 41, 42, 43, 41`,
com durações `8, 8, 6, 8, 8, 6`. O cronômetro reinicia na pose 40 ao parar
e continua em passos subpixel e nas inversões com velocidade não zero.
`tools/pack_stg1a_room1_walk.py` empacota as peças dos descritores no estado
STG1A, mantém os índices da paleta de Valis e aplica os offsets SAT de cada
peça. O ID 41 usa 16 px a X−8, em vez do alinhamento X−16 das poses de 32 px.
Os 128 tiles ocupam 1059–1186, após o banco dos eventos da sala.

Em `build/stg1a-area2-passos-20261204`, o comparador confirmou o ciclo nos
240 updates PCE e a SAT de Valis nos 200 pares PAL 2387–2586. Em caminhada,
são 94.484/94.484 pixels opacos (47.598 antes). A imagem completa 256×224
coincidiu em 11.468.800/11.468.800 após quantização RGB. No update 216 o
Type 18 aparece no PAL 2566. Valis está em X=68, pose 41, para a esquerda.
Quatro pulsos de A/C durante a caminhada preservaram os 200 quadros e
snapshots de VDP. Os testes de evento e do Continue de STG2A passaram.

`stg1a-area2-passos-eu-pal.cue`, ISO SHA-256
`b65ec01ecfe645e7c522913f44c0169c9605330dc44fcec64820c70d57345530`.
Genesis Plus GX, BIOS europeia, 49,701 Hz e 320×240. A referência PCE
continua sendo a rota sintética iniciada com o save estático. A correção
abrange Valis no chão da área 2. Para medir recortes que faltam da STG1A,
reusar a captura por peça com Valis no ar e no percurso até o buraco, antes
de comparar a entrada da área 3. O release em `dist/` permanece como estava.

## Retomada — poses aéreas da área 2 e entrada da área 3 — 4 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `574ebfe` com os ajustes locais
anteriores. Os relatórios estão em `build/stg1a-area2-ar-20261204`. O replay
PCE combina um pulo sustentado para a direita, um toque curto para a esquerda
e a queda pelo buraco pela direita. A pose 46 compõe três peças na subida.
A pose 47 compõe quatro peças no sentido da queda. O pack reaproveita a peça
656 das duas poses e mantém os offsets dos descritores `$867D` e `$AF6F`.
O banco de Valis tem 160 tiles em 1059–1218.

Na área 2, a borda esquerda dá suporte até X=132 na posição anterior ao
avanço horizontal. A saída a pé congela a pose da caminhada até a velocidade
de descida 16. Na descida do pulo, o corte para a pose 47 ocorre no passo
com velocidade 2. A velocidade armazenada continua a crescer após o limite
de cinco pixels por update. A aterrissagem é corrigida no update seguinte
à chegada ou à passagem pelo piso, como na captura PCE.

PCE solicita a área 3 no update 220, X=155/Y=368. A build EU/PAL reproduziu
a SAT e todos os 10.436.608 pixels quantizados dos 182 quadros visíveis da
área 2. A troca Type 16 → Type 18 aparece no PAL 2567 (update 216).
O PAL 2570 preserva na SAT o update 219 durante o carregamento. A área 3
é exibida no PAL 2571 e seu roteiro avança no 2572. Os testes de A/C dos
eventos e o Continue a frio de STG2A também passaram.

`stg1a-area2-ar-eu-pal.cue`, ISO SHA-256
`be061815259203545d704bb83c7c91fd20c94fa22e550f34a665bce5753d89d3`.
Genesis Plus GX com BIOS europeia, 49,701 Hz. A referência começa no save
estático do PCE. Na próxima comparação da área 3, usar a troca da CRAM e
do mapa no PAL 2571 como ponto inicial e alinhar o contador do roteiro à
inicialização da área 3 no PCE antes de comparar seus sprites e fundos.

## Retomada — alinhamento dos sprites de Valis com o PCE — 4 de dezembro de 2026

Build `build/stg1a-room1-walk-eu-pal-r2.iso`, EU/PAL a 49,701 Hz,
SHA-256 `0da2bdbba94fd867e379d8ed22f9c4cc111cdbd0f5372fe14a1f7d8a54502a68`.
O banco da área 2 tem 222 tiles de eventos e 160 tiles de Valis.

Comparei 200 quadros PAL (2388–2587) com os updates PCE 1–240, na cadência
6:5 e no recorte comum 256×224. As entradas RIGHT/LEFT em PAL 2397, 2443,
2493 e 2549 correspondem às mudanças PCE nos updates 13, 68, 128 e 195.
Capturas iniciadas um quadro PAL antes ou depois deslocavam os pares e davam
a impressão de erro de origem. Com a sincronização corrigida, a coordenada e
o desenho coincidem em todos os 200 pares.

No comparador quantizado para RGB de 3 bits, os 11.468.800 pixels da tela
comum coincidiram (100%). Fundo: 8.376.138/8.376.138; regiões de sprites:
788.662/788.662; Valis: 109.694/109.694. Types 16, 17 e 18 também coincidiram
integralmente, com 311.949, 88.462 e 1.289 pixels opacos. A comparação está
em [`comparacao-area2.png`](../build/stg1a-room1-walk-compare-r5-20261204/comparacao-area2.png)
e os dados em [`report.json`](../build/stg1a-room1-walk-compare-r5-20261204/report.json).

A referência PCE parte do save estático da STG1A e usa entradas sintéticas;
este replay não é uma captura ao vivo de gameplay no Mednafen. Retomar pela
comparação da entrada da área 3 e alinhar o contador do roteiro à troca de mapa
e CRAM no PAL 2571, conforme o checkpoint anterior.

## Retomada — posição dos sprites na entrada da área 3 — 4 de dezembro de 2026

Base `9aa3861`, branch `checkpoint/2026-12-01-frames`. Conferi a captura
EU/PAL da rota com queda (`build/stg1a-area2-ar-20261204/verified`) contra
a SAT da inicialização independente do PCE
(`build/stg1a-review-20261204/area3-entry/trace.json`, rotinas `$42A3` e
`$42D8`). A referência PCE parte do save estático. Usei as coordenadas já
convertidas para a origem da tela em ambos os sistemas.

O snapshot PAL 2570 tem o display desativado. No 2571, a CRAM da área 3 já
entrou, a SAT ainda guarda o tile 1003 da área anterior em (176, 11) e o PNG
mostra a faixa superior preta, partes do cenário anterior e partes do novo.
No 2572, o PNG já mostra o fundo da área 3 em toda a janela comum de 256×224.

Para os 23 quadros PAL 2573–2595, usar o contador gravado em `pal-vdp.json`
menos 1 como referência para a SAT do PCE. A peça superior do Type 19
(tile MD 1680, padrões PCE 688/732) fica em X=152 e bate em X/Y nos 23
pares. A peça esquerda do Type 22 (tile MD 1109, padrão PCE 480) fica em
X=14. Está abaixo da janela comum na primeira amostra e nas 22 seguintes
coincide em Y em 18 pares. Nos outros quatro, o Mega CD fica 8 px abaixo
do PCE.

| Quadro PAL | Update PCE | Y PCE | Y Mega CD |
| --- | --- | --- | --- |
| 2577 | 7 | 200 | 208 |
| 2582 | 13 | 152 | 160 |
| 2587 | 19 | 104 | 112 |
| 2592 | 25 | 56 | 64 |

O espaçamento regular sugere conferir quando a posição do Type 22 entra na
SAT nos quadros PAL que avançam dois updates. A medição cobre a peça indicada
e a janela de entrada, com a posição dos outros atores ainda em aberto.

Os registros já existentes confirmam que RIGHT altera `$24B9`, mas preserva
posição, câmera e SAT durante os 1027 updates da rota de controle PCE
(`build/stg1a-vram-layout-20261204/area3-control-gate-20261204/comparison.json`).
O `handoff.log` da build da queda registra a chegada a STG2A em (32, 160)
nas duas rotas testadas e o Continue a frio em (76, 160). O quadro misto da
saída da área 4 permanece documentado na auditoria de saída.

## Retomada — Type 22 e transição para a área 3 — 4 de dezembro de 2026

A diferença de 8 px registrada acima vinha do pareamento. A SAT capturada
representa a posição calculada na iteração PAL anterior. Usar o contador
anterior resolve também os quadros em que a lógica avançou dois updates.
Subtrair 1 do contador atual, como na medição anterior, deslocava a referência
PCE em um update nesses quadros. Exemplo: a SAT do PAL 2577 na build antiga
mostrava o update 6, em Y=208. O Y=200 pertence ao update 7.

O comparador `tools/compare_stg1a_area3_type22.py` confirmou os 23 pares
originais e os 854 pares da build nova (PAL 2574–3427, updates PCE amostrados
entre 2 e 1025). Em 794 pares a peça esquerda estava na janela PAL de 240
linhas. Em 170 pares o contador avançou dois updates. Os CSVs de ambos os
replays estão em `build/stg1a-area3-sprite-timing-20261204`.

O quadro misto era visível na build anterior. O carregador agora limpa a
SAT e aguarda o VBlank antes de habilitar o vídeo da área 3. No PAL 2571,
durante a troca de mapa e CRAM, a saída inteira fica preta. No 2572, a área
aparece completa, sem sprites antigos. O recorte de 256×224 coincide em
57.344/57.344 pixels com o fundo de referência do PCE após quantizar RGB
para três bits. O mesmo quadro era o primeiro completo na build anterior.
O roteiro começa a avançar no PAL 2573. A comparação cobre a rota em EU/PAL
de 49,701 Hz e usa a referência PCE em replay a partir do save estático.

`build/stg1a-area3-sprite-timing-eu-pal.iso` tem SHA-256
`0fefa7ee3deab7024b5f3d8b558e1e1cd66599f684e17d22feff30b03eb0fd33`.
Os PNGs e a SAT estão na pasta `verified` da captura. O resumo da
transição está em `transition.json`.

## Retomada — sincronização dos sprites da área 3 — 5 de dezembro de 2026

Os tiles dos atores passam a ser enviados após o VBlank que publica a SAT
da iteração anterior. As duas transferências podem ocorrer nesse VBlank.
O Type 22 foi movido para 1112–1363. O banco da abertura termina no tile 1111
e os bytes dos recursos gráficos são os mesmos.

No replay EU/PAL de 49,701 Hz, os 854 pares dos Types 19 e 20 conferiram em
posição, tamanho, presença na SAT e conteúdo dos tiles. A peça esquerda do
Type 22 conferiu nos mesmos 854 pares. Os sete quadros amostrados da abertura
conferiram, incluindo todos os 16 tiles da peça do update 8. Nos 15 PNGs
remedidos para o Type 19, os 1.634 pixels quantizados que distinguem as poses
conferiram com a pose esperada. A referência é o mesmo trace PCE derivado do
save estático.

PAL 2571 permanece preto durante a troca. O PAL 2572 exibe o fundo completo
da área 3 e coincide com os 57.344 pixels quantizados do recorte de referência.
Passaram as regressões de A/C nas áreas 2 e 3 e as duas rotas para STG2A,
incluindo Continue a frio. A auditoria de layout confirmou os limites dos
bancos de tiles e das tabelas VDP.

ISO `build/stg1a-area3-sprite-sync-eu-pal.iso`, SHA-256
`f27b2ab526df1a36891f4ddf14ce555bacad056aabd2b594fd238257cee7660d`.
Evidência local em `build/stg1a-area3-sprite-sync-20261205`, com
`actor-audit/type19-type20-frames.csv`, `type22-frames.csv`,
`visual-regression.json`, `event-actions` e `handoff`.

## Retomada — verificação EU/PAL e sprites da área 3 — 4 de dezembro de 2026

A recaptura longa usa EU/PAL a 49,701 Hz, 320×240, com o ISO atual 0da2bdbba94fd867e379d8ed22f9c4cc111cdbd0f5372fe14a1f7d8a54502a68. O roteiro PCE é o trace completo de build/stg1a-room2-replay-20261204/pce-script-vram-trace.json, derivado do save estático japonês; o trace antigo de 2026-12-03 perde entradas SAT depois do update 9 e não deve ser usado para comparar os atores tardios.

O replay PAL cobriu 1.073 quadros, alcançou o update 1027 no PAL 3427 e já mostra a quarta área no PAL 3450. As posições x=152 foram iguais nas amostras PCE 2/PAL 2573, PCE 3/PAL 2574, PCE 5/PAL 2576, PCE 7/PAL 2577, PCE 8/PAL 2578 e PCE 99/PAL 2653. O Type 22 teve 853/854 pares iguais, com 794 quadros visíveis; o único desencontro é um quadro repetido da SAT anterior durante avanço de dois updates no PAL 3422.

A pose PCE do update 1 em y=8 não aparece antes da entrada PAL. A troca exibe a imagem da área anterior no PAL 2571, preto no PAL 2572 e o primeiro quadro completo da área 3 no PAL 2573. Manter como diferença de entrada/timing para revisar; não deslocar coordenadas com base nisso. Nenhuma correção de código foi feita.

Artefatos: build/stg1a-area3-entry-eu-pal-r2-full-20261204/sprite-position-compare.json e current-type22.csv. Próximo passo: comparar as peças Type 19/20 e o restante dos quadros, conferir a sequência visual da saída para a área 4, depois concluir a área 4 e a passagem a STG2A.

## Retomada — comparação quadro a quadro dos Types 19 e 20 — 4 de dezembro de 2026

A correção da transição entrou em `dc90597` e foi enviada para
`origin/checkpoint/2026-12-01-frames`. A auditoria abaixo usa a ISO corrigida
`0fefa7ee3deab7024b5f3d8b558e1e1cd66599f684e17d22feff30b03eb0fd33`.
Comparei a SAT dos PAL 2574–3427 com a SAT do PCE pelo contador da iteração
PAL anterior. Foram 854 pares na janela de 320×240 do Mega CD. A posição
esperada veio dos descritores e da SAT do trace `pce-script-vram-trace.json`.

| Ator | Posição, tamanho e presença na SAT | Padrões na VRAM ao fim do quadro |
| --- | ---: | ---: |
| Type 19 | 854/854 | 544/854 |
| Type 20 | 806/854 | 608/854 |

O Type 19 manteve a posição em todos os pares. Em 302 pares do primeiro
banco, a VRAM capturada já continha a pose seguinte enquanto a SAT mantinha
a geometria da pose anterior. Em 14 de 15 PNGs amostrados, os pixels que
distinguem as poses mostram a pose seguinte. O caso restante mostra a pose
anterior durante a varredura, apesar do snapshot já conter a nova. Há ainda
oito divergências de hash no banco tardio. Em seis delas o hash confere com
a pose carregada mais recentemente.

O Type 20 teve dois sprites ausentes da SAT em 48 quadros, do update PCE
610 ao 704. Em todos, a pose em RAM estava desatualizada e o Type 19 mudava
de pose no mesmo update. O retorno antecipado de
`stage1a_update_room2_late_actor_tiles` deixa o Type 20 sem carregar a nova
pose nesse update. Na primeira fase há ainda 198 pares com a geometria
certa e a VRAM do fim do quadro já na pose seguinte do Type 20. Essa contagem
é de snapshots, com verificação de pixels feita para a amostra do Type 19.

No sprite complementar do update 8, a peça em (152, 10) tem a posição
esperada. Seu hash confere com os primeiros 13 tiles originais e três do
Type 22. O banco complementar chega ao tile 1111 e o Type 22 começa no 1109.

Relatórios locais em `build/stg1a-area3-sprite-timing-20261204/actor-audit`:
`type19-type20-frames.csv`, `actor-report.json` e `type19-early-raster.json`.
A captura complementar com IDs de pose em RAM está em `actor-audit-ram`.
Os três achados ficaram registrados para a próxima revisão do agendamento
das transferências de sprites e do limite dos bancos em VRAM.


## Retomada — captura r3 e posições dos sprites — 5 de dezembro de 2026

O alvo foi alterado pelo usuário para US/NTSC a 60 Hz. O ISO r3 abaixo continua sendo uma captura EU/PAL de 49,701 fps e serve como referência visual anterior, não como validação da cadência final. A versão NTSC deve usar H40/V28, 320×224 ativos, e um update PCE por VBlank; V30/240 linhas fica fora do perfil NTSC. O código de segurança US já é o padrão do build. O build atual usa 64 cores simultâneas.

A ISO r3, `build/stg1a-room1-walk-eu-pal-r3.iso`, mede 3.344.384 bytes e tem SHA-256 `f27b2ab526df1a36891f4ddf14ce555bacad056aabd2b594fd238257cee7660d`. A captura EU/PAL está em `build/stg1a-area3-entry-eu-pal-r3-full-20261205`: 1.073 quadros entre PAL 2378 e 3450, área 3 completa a partir do PAL 2573, update 1027 a partir do PAL 3429 e entrada da área 4 no PAL 3450.

A comparação quadro a quadro usa o trace PCE japonês do save estático e o SAT da iteração PAL anterior. O Type 22 conferiu posição em 854/854 pares, com a peça visível em 794; a base atual é 1112. O Type 19 conferiu o envelope em 785/854 pares. Uma ausência ocorre no update 608 durante a troca de mapa/paleta. As outras 62 diferenças são só as caixas: 35 têm 8 px de linhas transparentes na caixa SAT do PCE e 27 usam a caixa MD 32×32 para partes PCE 16×16. As amostras visuais favorecem offset (0,0), sem deslocamento consistente. O Type 20 alinhou todas as 413 poses visíveis; nos outros 441 pares estava fora da janela nos dois sistemas.

O relatório CSV detalha cada par em `build/stg1a-area3-entry-eu-pal-r3-full-20261205/sprite-position-compare.csv`; o resumo está em `sprite-position-compare.json`, junto com `current-type22.csv`. Essa execução não mudou o código do renderer. Ela confirma a posição no trecho roteirizado da área 3, mas não conclui STG1A nem substitui uma gravação de gameplay PCE. Próxima etapa: abrir os saves Mednafen fornecidos, comparar a seção interativa e fechar a área 4 seguindo a ordem original das fases PCE.

## Retomada — área 4 completa e passagem para STG2A — 5 de dezembro de 2026

Build `build/stg1a-area4-full-eu-pal-r5.iso`, SHA-256
`ca0942375c1f5989df7416bfdae012e05c90fbb9c155501c67d12997550e3692`.
Genesis Plus GX com BIOS europeia, 49,701 Hz. Comparei a rota vinda da
área 3 e a partida direta de um checkpoint da área 4. Ambas seguram RIGHT
até a saída. A referência é a inicialização separada da área 4 do PCE a
partir do save estático, com transferência após o update 237. O alinhamento
6:5 foi calibrado pela posição de Valis e da câmera antes do inimigo.

Na rota contínua, os dez pares finais amostrados da área 3 mantêm a
posição do Type 22. O PAL 3429–3432 fica preto durante o carregamento.
O 3433 mostra a área 4 com mapa, paleta e SAT prontos. O carregador restaura
os padrões base reutilizados pela área 3 e envia a paleta depois de preparar
a VRAM para que o VBlank não altere o endereço durante esses envios.

Em cada rota, os 198 quadros PAL cobrem a área 4 do update PCE 1 ao 237.
Foram 11.007.051/11.007.051 pixels de fundo e 111.041/111.041 pixels opacos
de Valis no recorte comum, após quantizar RGB. Valis reaproveita as peças
existentes e sua animação segue os updates de movimento até a parede.
O Type 2 conferiu em posição, quadro e orientação nos 81 pares com o ator.
Os 21.373 pixels do Type 2 conferem com o mapa de cores do port, com
5.233 coincidências sem a remapagem. O desenho corrige os 8 px em Y e o
espelhamento. Junto à parede, o mergulho reutiliza a trajetória relativa
existente a partir da posição atual. A escrita da pose usa bytes separados
para evitar o acesso desalinhado que travava o 68000 ao criar o inimigo.

Na mesma rota contínua, a tela fica preta no PAL 3634, a mudança de módulo
ocorre no PAL 3650 e o 3702 é o primeiro quadro visível de STG2A. A paleta
de STG2A já está completa nesse quadro e os sprites já estão na SAT. O
teste confirmou a chegada em (32, 160) e Continue a frio em (76, 160).
O teste separado da onda carregada marcou 3 pontos de dano no PAL 2742
com a aproximação calibrada de 122 quadros PAL de RIGHT.

Artefatos em `build/stg1a-area4-full-20261205`: `area3-to-area4.csv`,
`area3-exit-type22.csv`, `release-natural/area4-comparison.csv`,
`release-direct/area4-comparison.csv` e `release-check/handoff/handoff.json`.
O trace PCE encerra na transferência de disco e não mede as imagens de
carregamento de STG2A. Outros percursos e VCE de gameplay ao vivo continuam
fora da cobertura desta comparação.

## Retomada — auditoria de STG2A e saída para STG2B — 5 de dezembro de 2026

`STAGE2` agora grava o scroll horizontal no VDP enquanto mantém o HUD fixo.
O DMA anterior deixava a tabela de scroll zerada durante a caminhada. Em
`STAGE2A2` e `STAGE2B`, o compilador agrupava campos de um byte de
`StageCombat` em uma escrita longa no endereço ímpar `$FFC727`. O 68000
parava no meio da inicialização do encontro. A rotina passa a escrever cada
campo separadamente.

O primeiro quadro de cada módulo já tem mapa, HUD, SAT e as 64 palavras de
CRAM da sala. A tela fica escura durante a transferência de módulos. Após a
espera da BIOS, a entrada aguarda uma linha do intervalo `$E0–$E7` do V28
para habilitar a imagem ainda no blanking vertical. Isso elimina a faixa
preta que aparecia no topo do primeiro quadro nos testes intermediários.

| Primeiro quadro completo | EU/PAL 49,701 Hz | US/NTSC 59,923 Hz |
| --- | ---: | ---: |
| Entrada de STG2A `(32, 160)` | 2331 | 2325 |
| Trecho da cachoeira `(80, 172)` | 3131 | 3141 |
| Entrada de STG2B `(32, 128)` | 3418 | 3448 |
| Continue a frio em STG2B | 2332 | 2324 |

O replay percorreu as quatro telas de `STAGE2` e as duas de `STAGE2A2`.
O checkpoint de saída tem CRC válido e preserva posição e inventário no
Continue a frio nos dois perfis. Na rota PAL, a câmera fica 2 px atrás
do estado de movimento nos quadros 2433 e 2434, durante o primeiro encontro,
e volta ao valor esperado no 2435. O teste de campanha US/NTSC mais longo
chegou ao módulo do chefe de STG2C e parou antes de STG3A. A saída da
STG2A foi validada separadamente.

A referência de gameplay é o disco PCE japonês em Beetle PCE Fast,
retomado do fim da cidade em `states/city_pce_after_boss.mednafen.gz`.
O replay entra em STG2A e atravessa o primeiro fosso e as plataformas
seguintes. O CSV contém os 1.088 quadros PAL da entrada até STG2B, com 107
pares temporais no trecho inicial do PCE (59,820 Hz), em recorte de
256×224. Depois desse trecho, os percursos se separam. O PCE tem três
salas, terreno vertical, buracos e encontros diferentes. O port tem dois
módulos com janelas de partidas salvas e terreno contínuo no início. A
passagem original do PCE para STG2B ficou sem captura contínua. Os slots
`mc0` e `mc1` do diretório do usuário fornecem imagens da cachoeira, mas
o Beetle PCE Fast rejeita o formato de estado nativo do Mednafen.

Artefatos locais em `build/stg2a-audit-20261205`, com `comparison/frames.csv`,
`comparison/report.json`, `comparison/transicoes.png`, `final-pal` e
`final-ntsc`. ISOs de teste em `build/stg2a-frame-sync-eu-pal.iso` e
`build/stg2a-frame-sync-us-ntsc.iso`.

Para retomar a auditoria, use uma gravação nativa do PCE que termine em
STG2B e marque as transições das três salas antes de comparar os limites
de cada módulo. O replay `pce-path-842` chega às plataformas depois do
escorpião e tem estados intermediários em `s0900.bin` e `s1200.bin`.

## Retomada — scroll durante a coleta em STG2A — 5 de dezembro de 2026

A coleta de energia em X=160 disparava o primeiro efeito sonoro depois de
um Continue a frio. Nesse ponto, o sub-CPU ainda precisava preencher os
bancos PCM. O 68000 principal ficava esperando `CMD_PLAY_SFX` enquanto a
tabela de scroll ainda tinha o valor da imagem anterior. O sub-CPU agora
prepara esses bancos uma vez, junto com o primeiro `CMD_REPEAT_CDDA`, e
conserva a preparação sob demanda para os demais caminhos de áudio.

No mesmo replay EU/PAL, o scroll horizontal da camada A passou de −38 e
−38 para −40 e −42 nos quadros 2433 e 2434. O jogador avança de X=160 para
162 nesses quadros. O scroll conferiu com a câmera em todos os 741 quadros
visíveis de `STAGE2` em EU/PAL e em todos os 746 em US/NTSC. O HUD ficou
fixo nos dois perfis.

A primeira entrada em STG2A foi adiada pela preparação inicial em dois
quadros PAL e três NTSC. As entradas pelo percurso contínuo em `STAGE2A2`
e `STAGE2B` mantiveram os quadros da revisão anterior. A tela mostrou
mapa, HUD, sprites e paleta completos na entrada em STG2B, e o Continue a
frio restaurou `(32, 128)` com o inventário salvo nos dois perfis.

Capturas locais em `build/stg2a-scroll-transition-20261205`, com
`EU-PAL-scroll.csv`, `US-NTSC-scroll.csv` e os CUEs em `EU-PAL` e `US-NTSC`.

A gravação independente no Mednafen 1.32.1 reproduziu os saves do usuário
da cachoeira a partir do disco japonês. O replay chega ao chefe. As
tentativas de combate terminam no bloco STG2A, sem gravar a passagem original
para STG2B. O slot de referência `.mc2` da raiz carrega o bloco STG2B e
permitiu registrar uma sequência de controle da floresta.

No port, os quadros PAL 3361–3417 ficam pretos. O 3418 é o primeiro
quadro visível de STG2B. Em NTSC, o preto cobre 3381–3447 e a imagem
entra no 3448. O CSV `port-transition-frames.csv` descreve a janela PAL.
Após a entrada, `stg2b-controle-frame-pairs.csv` pareia 21 quadros PAL com
a captura da floresta carregada separadamente no Mednafen, em função do
tempo desde o início de cada sequência. A imagem do port tem uma faixa
escura acima da floresta que a referência do save não tem. Esse controle
não mede a duração da transição no PCE.

## Retomada — STG1A US/NTSC confirmada com BIOS v1.00 — 5 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base antes deste registro `1d73473`.
O alvo continua US/NTSC 60 Hz, H40/V28, 320×224. A recaptura foi repetida com
a BIOS US v1.00 indicada pelo usuário, SHA-256
`779B09A46C25AE2B1493E0EC7E1AAF4B5963AA2E13B3AA1378B2CE5CCCCCA2E9`.

Na rota de 4.071 quadros a 59,923 Hz, os 237 updates da área 4 continuam 1:1
com o trace PCE derivado do save estático: posição do jogador em 237/237,
13.308.237/13.308.237 pixels iguais no recorte PCE compartilhado, Type 2 em
97/97 poses SAT e 25.562/25.562 pixels iguais após remapeamento. O módulo troca
para STG2A no quadro NTSC 3922; a imagem começa no 3982. Relatórios em
`build/stg1a-area4-full-20261205/ntsc-audit/release-natural-clean-us-bios`.

As ações NTSC da área 4 passaram: contato 24→22 HP e 90 ticks de
invulnerabilidade; RUN+DOWN derrota o Type 2 no quadro 2848 sem ferir Valis;
diagnóstico com 20 HP mede 3 de dano no dash, 3 no PCE II carregado e 2 no PCE
II rápido. PCE II virado para longe não acerta, o controle sem ataque mantém o
inimigo em 2 HP e toma só contato, RUN+DOWN não cria onda e UP+C gasta 4 MP sem
criar onda normal. A/C também não altera os scripts dos atores nas áreas 2 e 3
em NTSC; o Type 18 aparece no update-fonte 216 (quadro NTSC 2626), e 38 imagens
da área 2 e nove da área 3 coincidem entre os controles. A trilha validou também a
saída da fase e o Continue em NTSC: checkpoint e inventário são preservados,
inclusive uma posição STG2A deslocada para X=86 após reboot. Artefatos estão
em `build/stg1a-area4-full-20261205/ntsc-audit/events-clean-us-bios-r3` e
`handoff-clean-us-bios-r2`.

O trace visual PCE continua sendo um replay sintético iniciado de estado
estático; não equivale a gravação nativa de gameplay. STG1A segue aberto para
produzir referência PCE ao vivo de VCE/CRAM e caracterizar atores fora das
rotas medidas. Não iniciar revisão final de STG2A antes de resolver essas
lacunas ou registrar que a fonte necessária não existe nos saves fornecidos.

Foi localizado o CUE PCE em `H:\Valis_3_(NTSC-J)_[TJCD0009]`. O estado
`city_pce_after_boss.mednafen.gz` roda no Beetle PCE Fast a 59,820 Hz e foi
capturado por 4.200 quadros; é uma sequência narrativa e o estado muda para
STG2A perto do quadro 3612, sem gameplay STG1A. O estado estático
`states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1` é
decodificável, mas `retro_unserialize` do core local o rejeitou. Mednafen
1.32.1 abriu o disco, porém Computer Use não conseguiu ativar a janela para
carregar o slot; nenhum save original foi alterado. Captura narrativa em
`build/stg1a-area4-full-20261205/ntsc-audit/pce-live-rescue-r1`.

O parser confirma que o estado estático STG1A e a serialização atual do core
Beetle PCE Fast usam esquemas diferentes (240 campos contra 210; por exemplo,
`cdda.CDDADiv` tem 8 bytes no estado e 4 no core). A tentativa de adaptar esse
estado não produziu uma captura de gameplay válida. As alterações rastreadas
que já estavam no workspace — `dist/valis3_mcd.json`,
`game/res/gfx/stage2b_state_maps.bin` e `tools/pack_phase2_wide.py` — permanecem
fora do commit de documentação.

## Retomada — CRAM do replay PCE estático — 5 de dezembro de 2026

Executei o loop PCE `$42D8` sem entradas de jogador e com VBlank sintético,
partindo do estado estático STG1A. Na área 2, os 334 updates cobrem a aparição
de Type 18 no update 216; as 334 snapshots de CRAM são idênticas. Na área 3,
1.027 updates foram executados e 35 snapshots selecionadas (updates 1–30,
607–609 e 1026–1027) são idênticas entre si. Na área 4, as 237 snapshots são
idênticas. Os dumps têm 1.024 bytes cada (512 palavras CRAM PCE). Esse resultado
descreve somente o replay sintético derivado do save estático; não verifica
mudanças de paleta durante gameplay real.

Relatórios e dados em
`build/stg1a-area4-full-20261205/ntsc-audit/pce-source-area2-ntsc-r1.json`,
`pce-source-area2-cram-ntsc-r1`, `pce-source-area3-ntsc-r1.json`,
`pce-source-area3-cram-ntsc-r1`, `pce-source-area4-ntsc-r1.json` e
`pce-source-area4-cram-ntsc-r1`. Manter como lacunas da STG1A a trajetória de
câmera pós-dano, atores fora da rota observada e a captura VCE/CRAM nativa.
Seguir a ordem de fases do disco PCE quando essas evidências estiverem
resolvidas ou quando ficar documentado que não há save STG1A de gameplay entre
os arquivos fornecidos.

## Retomada — floresta e transição nativa para STG2B — 5 de dezembro de 2026

A primeira janela de STG2B começava no BAT 0 e exibia seis linhas vazias
entre o HUD e a floresta (Y=40–87 no Mega CD). O empacotamento agora inicia
essa janela no BAT 7 e completa sua parte inferior com as linhas que já
estavam na segunda janela. A alteração troca as referências do mapa e usa a
mesma coleção de tiles e paleta. As 48 linhas aparecem no primeiro quadro
da floresta e nos 20 seguintes em EU/PAL e US/NTSC. O Continue a frio
restaurou a posição (32, 128) e o inventário nos dois perfis.

No Mednafen 1.32.1, o replay de comandos reproduziu a vitória começando de
um estado salvo durante a luta, quando o chefe tinha 45 HP. A gravação do
disco japonês segue continuamente pela derrota, a saída da cachoeira e a
entrada na floresta. O estado final confirma o bloco STG2B.

| Marco | PCE | Mega CD EU/PAL | Mega CD US/NTSC |
| --- | ---: | ---: | ---: |
| Primeira explosão da derrota | 1718 | | |
| Início do escurecimento da cachoeira no PCE | 2083 | | |
| Primeiro quadro preto da passagem | 2133 | 3361 | 3381 |
| Primeiro quadro com cenário de STG2B | 2295 | 3418 | 3448 |
| Primeiro quadro de STG2B com a personagem | 2296 | 3418 | 3448 |
| Duração da tela preta | 2,708 s | 1,147 s | 1,118 s |

O vídeo nativo tem 2.601 quadros. Cada CSV pareia 599 quadros da gravação,
de 1718 a 2316, com o perfil do Mega CD mais próximo pelo tempo de vídeo
relativo ao primeiro quadro com cenário e personagem. No PCE, a explosão e
o escurecimento precedem o carregamento. No Mega CD, o fim do trecho
jogável da cachoeira é seguido diretamente pela tela preta.

Artefatos locais em `build/stg2b-transition-audit-20261205`:
`transicao-pce-nativa/capture.mov`, `transicao-comparada.png`,
`transicao-relatorio.json`, `US-NTSC-transicao-quadro-a-quadro.csv` e
`EU-PAL-transicao-quadro-a-quadro.csv`. A imagem
`floresta-antes-depois-pce.png` mostra a correção do recorte da floresta.

## Retomada — animação de dano da STG1A em NTSC — 5 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`; base desta retomada `80a798a`. O alvo
permanece US/NTSC 60 Hz, H40/V28, 320×224, dentro das 64 cores simultâneas do
Mega Drive.

- O trace parte do save estático STG1A e usa entradas sintéticas RIGHT 1–141,
  LEFT 142–180 e neutras depois disso. O loop PCE `$42D8` foi executado com
  VBlank sintético e as três chamadas PSG ignoradas. Isso não é uma captura de
  gameplay nativa do Mednafen. A tentativa sem os skips de PSG parou em `$5548`;
  use `call_source_frame_with_sound_skips` para reproduzir este trace.
- Primeiro contato: update PCE 317, HP 24→22 e temporizador 90. A animação
  muda nos updates 318–363 (46 updates); a pose normal retorna em 364. A
  invulnerabilidade continua até o segundo contato no update 407, quando HP
  cai para 20 e o temporizador reinicia em 90.
- O packer agora reúne PCE II (23 quadros), RUN+DOWN (32) e dano (46): 25
  padrões de sprite, 101 quadros, 199 entradas SAT e 256 tiles nos IDs
  997–1252. O bloco Type 2 permanece em 1280–1443. A paleta PCE 5 mapeia sem
  erro para a CRAM 3 do Mega Drive.
- `stage1a_state.c` seleciona a pose de dano pelo temporizador. A compilação
  US/NTSC gerou `build/valis3-stg1a-hurt-ntsc-r1.iso` (SHA-256
  `F79F20A485E52E1FC008A6CC10983D1ECDEAD332FB71F31FF37D24E95519BD5D`). O
  Genesis Plus GX reportou 59,923 Hz. A captura reproduziu o primeiro contato
  em RAM 2843 e o segundo em RAM 2933; RUN+DOWN continuou causando 3 de dano e
  derrotando Type 2 no quadro 2848.
- Evidências locais em
  `build/stg1a-area4-full-20261205/ntsc-audit/`: `pce-post-damage-state-r5.json`,
  `pce-post-damage-source-r5/`, `action-hurt-r1/` e
  `combat-hurt-clean-us-bios-r3/`.

A revisão quadro a quadro corrigiu dois problemas no empacotador: ordem de bits
horizontal dos tiles PCE e aplicação duplicada do flip nas poses capturadas
viradas à esquerda. A build experimental `build/valis3-stg1a-hurt-ntsc-r3.iso`
tem SHA-256 `71A948D31E7ED12E757378FD98B10E36EFFF583BC5190692CF87EEA4015040A9`.
Genesis Plus GX reportou 59,923 Hz; contato e dash passaram novamente.

Os 46 updates PCE 318–363 e os quadros Mega CD 2845–2890 estão alinhados em
(0,0). A máscara-fonte confere em 23.052/23.052 pixels; o alvo confere
integralmente em 38/46 quadros. Os oito restantes (348–355) têm um efeito claro
sobreposto no alvo, sem gameplay PCE disponível para validar a origem. Relatório
e imagem: `build/stg1a-area4-full-20261205/ntsc-audit/damage-pixel-audit-r1.json`
e `damage-crop-pairs-r3.png`.

Próxima ação: identificar a diferença visual dos updates 348–355 sem declarar
paridade pixel a pixel para eles. Continuam abertas a captura PCE ao vivo de
VCE/CRAM e a verificação dos atores fora da rota. Não fechar STG1A nem avançar
para STG2A até registrar esses limites; depois, seguir as fases na ordem do
PCE.


## Main branch history (d4eddb5)


## Integração e capturas do Mednafen - 11 de dezembro de 2026

O merge local `330ba34` reuniu `73fb5c0` e `7d4b6b6`. O projeto conserva as
duas compilações e os estados de referência. O CUE antigo em `dist/` continua
usando cópias locais dos WAVs no subdiretório original. As ISOs experimentais
ficaram em `build/pce_parity/merge-7d4b6b6/{campaign,sgdk}/valis3.cue`.

A extração leu oito saves do Mednafen 1.32.1 e comparou o terreno com a
faixa 2 do TJCD0009, INDEX 01 no setor 3365, bytes 16 a 2063 de cada setor
MODE1/2352. A ferramenta `tools/extract_mednafen_saves.py` registra PC, MPR,
câmera, hashes, registradores, paleta VCE e dados de vídeo em
`build/pce_parity/mednafen/`. O README contém o comando de reprodução.

| Slot | Fase | SHA-256 abreviado | Igual a arquivo do projeto | Palavras BAT verificadas | Amostras remapeadas na conversão |
|---|---|---|---|---:|---:|
| mc0 | STG2A | 06b6400c5863 | Sim | 1024 | 189 |
| mc1 | STG1A | ab61fd0e590b | Novo | 1088 | 0 |
| mc2 | STG2C | cda6fa4b2149 | Sim | 1156 | 0 |
| mc3 | STG2C | 1cd6c70549d5 | Sim | 1024 | 0 |
| mc4 | STG3A | d8d9968aab95 | Novo | 1156 | 0 |
| mc7 | STG2C | c36bf5554c2d | Novo | 1088 | 0 |
| mc8 | STG2A | 4c27dac6ec72 | Novo | 1024 | 225 |
| mc9 | STG4A | 6acbecc9dfa7 | Sim | 1088 | 3 |

Conferidos 88 binários e 8648 palavras BAT. O comparador de previews encontrou
84049 amostras RGB exatas em 94208 pontos da área jogável. A pré-visualização
do Mednafen é reamostrada de 256 para 288 pixels. Essa contagem não comprova
paridade visual completa. As quatro capturas novas ficaram separadas das
referências existentes. STG3B, STG4B, STG4C e STG5A continuam sem saves.

A campanha precisava de dois recursos ausentes. O empacotador
`tools/pack_stage_actor_frames.py` gerou os três quadros e a paleta pelo mc9.
A cópia de referência gerou os mesmos bytes. Em STAGE4AX.MMD, os quadros
ocupam 4608 bytes a partir de 17870 e a paleta ocupa 128 bytes a partir de 14670.
Os testes de terreno, paleta, disco e extração passaram (12 casos).

Genesis Plus GX com BIOS US, 59,923 Hz e 54 faixas de áudio por imagem.
A cena 10 exibiu o cemitério e o personagem se moveu com o direcional
(`campaign/stage4ax-move/`). O SGDK exibiu o diálogo da STG1A
(`sgdk/boot/`) e passou a verificação dos 20 arquivos ISO9660. A compilação
SGDK usou os recursos locais existentes e os WAVs de `build/extracted/audio`.

Ao selecionar CITY, a campanha abre a cena 13 e permanece em preto.
A compilação de controle restaurou ip.s, sp.s e ipx.c de 7d4b6b6 com os mesmos
recursos do mc9. Os quadros 2820, 3350 e 4111 saíram idênticos e pretos nas
duas imagens com Start em 600, 2250 e 3000. Ver `campaign/probe.log` e
`control/boot.log`. O próximo passo é comparar a execução de STORY06
durante a segunda transferência de vídeo com o replay anterior da cidade.
Continuam abertas as diferenças dos updates 348 a 355 da STG1A.

## CITY e a abertura STORY06 em US/NTSC — 11 de dezembro de 2026

O 68000 registrou uma exceção de endereço antes da segunda transferência
de vídeo. Nos estados dos quadros 2400, 2490, 2700 e 3400 o PC permanecia
em `$210`. A pilha em `$FFFCA2` registrou o endereço ímpar `$202027`, a
instrução `$3618` e o PC de retorno `$FF1286`. O código em `$FF1284` usava
`MOVE.W (A0)+,D3` para ler a distância LZ4. O compilador havia combinado
as duas leituras de bytes. As evidências anteriores estão em
`build/pce_parity/merge-7d4b6b6/campaign/cpu/`.

Em `game/src/story.c`, a leitura dos dois bytes da distância agora usa
acessos voláteis de 8 bits. A listagem da nova compilação confirma dois
`MOVE.B` em `$FF127E` e `$FF1280`. Os dados dos filmes foram preservados.

Os testes usam o Genesis Plus GX, a BIOS US e a imagem de 54 faixas de
áudio em `build/pce_parity/city-unaligned-r1/city.cue`. O SHA-256 da ISO é
`d0102cbe23181c5d9e4305e1d06aadd4ace35ebb922a99dfb62cef3cbbcb9de4`.
O teste `tools/test_city_intro.py` usa os mesmos argumentos de núcleo,
BIOS, CUE, símbolos e pasta de saída do teste de integração da cidade.
Com a ISO anterior ele falhou no quadro 3500, ainda na cena 13.
Na nova ISO, o quadro 2820 mostra a abertura e START no quadro 3000
leva à rua. A posição X passou de 32 a 77 entre os quadros 3500 e 3700.
As capturas ficam em `intro-docker/` junto da imagem de teste.

O teste `tools/test_city_integration.py --campaign-transfer` passou em
45.000 quadros sem pular os filmes. O replay percorreu os capítulos 13 a 19,
as salas 0 a 6 e os dois confrontos. As verificações de paleta e rolagem
passaram. A entrada na STG2A preservou os seis campos do inventário e do
estado do jogador. Ver `full-docker.log`, `full-docker/story.json`,
`full-docker/visual-checks.json` e `full-docker/handoff.json`. A próxima
pendência da STG1A continua sendo a sobreposição nos updates 348 a 355.

## STG1A: banco de dano preservado em US/NTSC — 11 de dezembro de 2026

Base local `4ad6ecb`, mesmo checkout `main`, sem commit nem push nesta
retomada. `dist/` e todos os arquivos preexistentes foram preservados.

Reproduzidos os oito updates 348–355 com a imagem de CITY validada. A causa
era a colisão de VRAM: `stage_items_upload()` escrevia os 13 ícones nos tiles
1216–1228 depois de carregar os tiles 997–1252 da animação de ação/dano.
O SAT e a paleta não eram a causa. O conteúdo corrompido correspondia aos
ícones carregados pelo IPX. `STG1A_ITEM_TILE` agora vale 1253, reservando
1253–1265 antes de Type 2 em 1280–1443. Três `_Static_assert` impedem que
ação, itens, Type 2 e a tabela SAT se sobreponham em futuras compilações.

Novas ferramentas: `capture_stg1a_damage_source.py`,
`capture_stg1a_damage_target.py` e `compare_stg1a_damage.py`, em `tools/`.
O trace usa o save estático STG1A `e102458a5ed9…`, nunca o mc1 novo. Foram
executados 407 updates do código original `$42D8`, com RIGHT 1–141, LEFT
142–180 e neutro depois disso; os contatos permanecem em 317 e 407. VBlank
é sintético e três chamadas PSG são ignoradas. Há 48 snapshots de VRAM/VCE,
MPR por update e coordenadas de origem no relatório. Não é uma gravação de
gameplay nativo do Mednafen.

Imagem corrigida: `build/pce_parity/damage-vram-r1/damage.cue`, 54 faixas de
áudio. SHA-256 da ISO:
`f4b15a10ecf682e5c959fe4f480b6326aecf113aa4024ae1c5377520ae26f6c3`.
Compilação isolada `make all REGION=US VIDEO=NTSC`; Genesis Plus GX com BIOS
US, 59,923 Hz. A comparação verifica todos os 46 quadros de dano, a máscara
completa do sprite reconstruída do SAT/VRAM/CRAM e os 23.052 pixels opacos
do jogador no vídeo, normalizados para canais nativos de três bits.

- Imagem anterior: 38/46 quadros, com 527 pixels de máscara/cor diferentes
  e 404 pixels opacos diferentes por quadro nos updates 348–355. O teste
  falha e lista os 13 tiles sobrescritos.
- Imagem corrigida: 46/46 quadros e 23.052/23.052 pixels opacos conferem.
  O banco completo de animação e os 13 ícones na nova posição conferem.
- Contato: HP 24→22→20, intervalo de 90 updates do inimigo.
- Dash: 2→0 HP; diagnóstico com 20 HP confirma 20→17. Jogador manteve 24
  HP e temporizador de dano zero nos dois casos.
- `py_compile` das três ferramentas e `git diff --check` passaram.

Evidências em `build/pce_parity/damage-source-r2/`,
`damage-baseline-r5/` e `damage-vram-r1/`. O comparador da versão corrigida
é `comparison-r2.json` e `comparison-r2.png`; o teste de contato que passou
é `contact-r2/` (`contact/` reteve o resultado da primeira execução cuja
asserção de tempo ainda supunha ausência de pausa de áudio). A imagem
`before-after-update348.png` mostra a corrupção e a correção no emulador.
Comandos, escopo e limites em `docs/stg1a-damage-validation.md`.

Pendência reproduzida: o primeiro som de impacto mantém o temporizador em
90 nos quadros RAM 2843–2846. O HP residente muda em 2845, e o segundo
contato vem em 2936: 93 quadros de vídeo para 90 updates. O SAT enfileirado
aparece um quadro depois da atualização de RAM. Nesta execução, updates
318–363 mapeiam para vídeo 2848–2893; 348–355 mapeiam para 2878–2885.
O teste marca o item da área 4 como coletado, isolando a pausa de áudio da
coleta. Com esse item presente, 141 quadros de RIGHT não chegam ao limiar
de spawn. `engine_audio_command()` em `game/src/engine.h` espera as duas
fases do handshake do Sub CPU sincronicamente. Próxima ação: medir esse
handshake e corrigir a espera sem perder SFX, depois repetir a rota com o
item presente e comparar timing nativo no PCE. Os demais atores, a rota
integral da STG1A e a validação PCE ao vivo continuam pendentes.

## STG1A: efeitos sem pausa de carga e com novo disparo — 11 de dezembro de 2026

Corrigidos dois problemas em `game/src/spx.c`. A STG1A retomada por CONTINUE
não chama `CMD_REPEAT_CDDA`; a carga de 12.288 bytes de efeitos ocorria
durante o primeiro `CMD_PLAY_SFX`. O banco passou para o boot do SPX, antes
do loop de comandos. O protocolo síncrono de duas fases não foi alterado.
Além disso, o canal PCM 2 precisa estar desligado ao escrever `PCM_ST` para
recarregar o endereço. O primeiro impacto usava o endereço residual do
boot; o segundo ficava no loop silencioso. O disparo agora usa `0xFE` antes
da configuração e `0xFC` depois, mantendo o canal de voz habilitado.

Imagem `build/pce_parity/audio-preload-r1/audio.cue`, US/NTSC, 54 faixas.
SHA-256 da ISO:
`12693cf7cc2c8374f18aa81da0c38229feb42dd2ecb29c90954e71b17af50258`.
Os 25 arquivos ISO9660 conferem com os módulos vinculados. Símbolos,
listagem SPX, módulos e relatório estrutural estão na mesma pasta.

Genesis Plus GX com BIOS US, 59,923 Hz:

- Imagem anterior reproduziu 93 quadros entre contatos. Com o item presente,
  RIGHT 141 não fazia o inimigo nascer. Os testes novos falharam como esperado.
- Correção passou com e sem coleta: contatos nos quadros RAM 2843 e 2933,
  HP 24→22→20, um update do inimigo por quadro durante a rota. Coleta em
  2574, magia 255→7 e spawn preservado.
- Banco PCM pronto antes da rota. Endereço reiniciado nos dois impactos;
  correlação do WAV com a amostra convertida de 0,950 e 0,951. Coleta: 0,944.
  Antes, o primeiro impacto tinha correlação 0,118 e o segundo era silencioso.
- Os dois replays passaram novamente 46/46 poses e 23.052 pixels opacos do
  jogador. Fonte 318–363 agora corresponde ao vídeo 2845–2890.
- Dash real 2→0 e diagnóstico 20→17 passaram, sem dano ao jogador.
- CITY completa passou 45.000 quadros, filmes, salas 0–6, dois confrontos,
  paleta, rolagem e preservação dos seis campos na entrada da STG2A.

Aceitação final: `audio-preload-r1/{contact-r2,pickup-r2,dash,dash20,city}/`
e logs irmãos. Relatórios de áudio e dano têm sufixos `-r2-audio.json` e
`-r2-damage.json`. As primeiras pastas `contact/` e `pickup/` preservam
capturas válidas cuja asserção também lia memória anterior à inicialização;
essa checagem foi restringida ao gameplay e repetida com sucesso.

`tools/capture_stg1a_damage_target.py` ganhou `--audio`, `--pickup-present`
e `--strict-timing`; `tools/compare_stg1a_audio.py` valida RAM PCM e WAV.
Comandos e escopo em `docs/stg1a-audio-validation.md`. Os efeitos convertidos
foram preservados, inclusive a origem mista PCE/Genesis e a reutilização de
magia para coleta. Isso não comprova identidade de efeitos nem timing nativo
PCE. O oráculo de dano continua com VBlank sintético e três skips PSG.
Próximo passo: capturar gameplay nativo PCE com áudio e entradas equivalentes.
Continuam pendentes os itens/atores restantes e a rota integral da STG1A.
Mesmo checkout, sem commit nem push; `dist/` e arquivos preexistentes preservados.

Tentativa seguinte de captura nativa: o núcleo local Beetle PCE
`build/extracted/beetle-pce-libretro/mednafen_pce_libretro.so` exige
`GLIBC_2.38`, ausente em `megacd-build`. `native-audio-probe-r1/` não contém
captura válida; o erro está em `native-audio-probe-r1-start.log`. O Docker
teve primeiro um EOF ao criar o contêiner; foi localizado o contêiner em
estado Created e iniciado uma única vez, terminando pelo erro de ABI. Não
há processo pendente. Próxima ação executável: usar ambiente compatível ou
recompilar uma cópia isolada desse núcleo, preservando o binário existente.
Verificar a cadeia do save derivado `input/room3-entry/frame-0030.state.gz`
até o save estático STG1A antes de usá-lo como referência de aceitação.

## STG1A: captura PCE nativa e correção de figurino preparada — 11 de dezembro de 2026

O núcleo PCE existente carregou no WSL Ubuntu-24.04, glibc 2.39; não foi
necessário recompilar nem alterar Docker. `native-audio-probe-r2/` executou
407 quadros e `native-contact-r1/` executou 450 com áudio, RAM, SAT, estados
e vídeo. A rota RIGHT141/LEFT39/neutro registra HP 24→22→20 em 317/407.
Os quatro campos X/Y/HP/timer conferem em todos os 407 updates do oráculo
sintético. Não há skips de PSG ou VBlank sintético nessas capturas nativas.

`verify_stg1a_native_source.py` passou a cadeia original mc1 → hud-source840
→ room1-script/end → room2-script/end → room3-entry30 por hashes, identidade
importada e endpoints RAM/SAT. Ver `native-source-chain.json`. Não se trata
de uma nova execução contínua da cadeia inteira.

A captura revelou erros que a comparação sintética anterior não detectava:
Yuko já usa armadura na área 4, mas o alvo ainda usa o vestido do save inicial;
o piscar nativo ocorre durante o dano e usa `$22D0 & 2`, não o bit 2 do timer;
o efeito atual tem correlação exploratória de apenas 0,138 com o impacto
nativo. Os 13 bytes da rotina `$5161` conferem com o disco retail: faixa 2,
INDEX 01 225, overlay setor 32, offset `$1161`, MPR2 `$80`.

Preparados `pack_stg1a_native_player.py`, banco separado de 160 tiles de
caminhada, 256 tiles de ação com armadura e paleta da área 4. O manifest
`native-player-assets-r1/manifest.json` registra fontes, hashes e perdas:
jogador sem remapeamento de cor; arma tem 140 pixels remapeados. A área 2
continua com o banco anterior. `stage1a_state.c` carrega o banco novo e
aplica o piscar a cada dois updates por um contador independente. CONTINUE
reinicia a fase visual, pois o checkpoint não guarda o contador PCE.

Ainda NÃO houve build nem execução Sega CD destas alterações. `py_compile`
e `git diff --check` passaram. A sessão atingiu 156222/258400 (60,46%) e
preparou transferência. Próximo trabalho: build isolada, comparador de
vídeo/VRAM/VCE/SAT nativo (incluindo a fase de piscar), regressões com coleta,
dash e CITY. Áudio nativo ainda não substituiu o banco atual. Ver
`docs/stg1a-native-validation.md` e
`build/pce_parity/handoff-stg1a-native-player-20261211.md`.

Durante esta sessão o HEAD passou de `4ad6ecb` para `02ae98c`, contendo as
correções anteriores de VRAM/PCM. Esta sessão não executou commit nem push.
As novas mudanças permanecem no checkout; preservar o commit observado,
`dist/`, saves, BIOS e todos os não rastreados. Nenhum teste/build ficou ativo.

## STG1A: armadura, piscar e som nativo validados — 11 de dezembro de 2026

Retomada no mesmo checkout, HEAD `02ae98c` preservado, sem subagentes.
O usuário pediu ao final concluir, fazer commit/push e encerrar. O escopo
publicável deste checkpoint é a correção e validação do jogador da área 4;
os demais atores, ações nativas e a rota integral continuam pendentes.

`native-player-r1/native.cue` compilou e confirmou a armadura e o piscar.
`compare_stg1a_native_player.py` verifica o SAT/VRAM/paleta e pixels reais
dos dois emuladores. O vídeo PCE começa três linhas antes da origem do alvo;
o SAT aparece no vídeo seguinte em ambos. CONTINUE reinicia a fase global:
o replay começou em 2530 para alinhar os dois bits baixos. O início padrão
2527 reproduziu a diferença de fase; não foi ajustado o jogo pelo timer.

Imagem final isolada `build/pce_parity/native-audio-r2/native.cue`, US/NTSC,
54 faixas, SHA-256 da ISO
`2116add3d487bedf966ca4d38bd1a2c29331f1ba06845cfc7056f3bdb02da953`.
Os 25 arquivos ISO9660 conferem integralmente com os módulos vinculados.
`dist/`, saves, BIOS e todos os arquivos preexistentes foram preservados.

- Dano, com e sem coleta: 46/46 quadros, incluindo 24 ocultos; 11.646 pixels
  opacos do jogador conferem em cada replay. Bancos de ação/caminhada, itens
  e paleta íntegros. Caminhada/parada: 4/4 amostras, 2.231 pixels exatos.
- Contatos em 2846/2936, HP 24→22→20, sem pausa nos 90 updates. Coleta em
  2577 preserva o spawn e equipa a magia 7.
- Dash final: 2→0 e diagnóstico 20→17, jogador em 24 HP sem timer de dano.
  Primeiras capturas foram reprovadas pela leitura de Word RAM anterior à
  inicialização. A asserção passou a cobrir a rota inteira desde 2527;
  `dash-r2/` e `dash20-r2/` passaram com a mesma ISO.
- CITY: 45.000 quadros, filmes 13–19, salas 0–6, dois confrontos, paleta,
  rolagem e os seis campos de inventário preservados na entrada seguinte.

`pack_stg1a_native_audio.py` adiciona o efeito de dano nativo como ID 4,
acionado um update depois da perda de HP. O efeito do inimigo e os quatro
efeitos anteriores mantêm seus bytes/IDs. Origem: WAV nativo CDDA zero,
amostras 233718..249856; conversão para mono, 11.025 Hz e sete bits.
O manifest registra a perda de estéreo pequena, normalização e filtros.

O banco cru maior excedia o SPX. Agora `city_sfx_packed.bin` usa Huffman/XOR
sem perda: 12.825 bytes compactados, 16.384 expandidos diretamente na PCM
no boot. A RAM real confere integralmente, inclusive antes da rota. A voz
continua depois do banco de efeitos. SPX 57.196 bytes, 148 até seu limite;
não foi alterado o mapa do linker nem a proteção contra sobreposição.

Os dois disparos passam reinício, audibilidade e timing. Correlação bruta
com o PCE: 0,90726/0,89960. O segundo inicialmente reprovou 0,90; a causa
foi identificada no filtro adicional de DC do GX (`blip_buf.c`,
`bass_shift=9`). Usando esse coeficiente fixo na referência PCM, as
correlações são 0,95734/0,95245; erros de início −0,907/−0,658 ms.
O teste retém as métricas brutas e exige 0,90 após o filtro e erro até 2 ms.
O áudio antigo continua reprovando o comparador atualizado. Não é áudio
sem perdas nem equivalência estéreo integral.

Evidência final em `native-audio-r2/`: `contact-native.json`,
`pickup-native.json`, `walk-native.json`, `contact-audio-r2.json`,
`pickup-audio-r2.json`, `dash-r2/`, `dash20-r2/`, `city/` e logs irmãos.
`native-contact-r2/` repetiu 450 quadros com RAM/SAT/WAV idênticos à primeira
captura; a cadeia original passou novamente em `native-source-chain-r2.json`.
Não foi reexecutada a cadeia inteira desde o boot. A captura não usa skips
de PSG ou VBlank sintético. Comandos e limites em
`docs/stg1a-native-validation.md`.

Próxima implementação: capturar ataque/dash nativos com os mesmos inputs
e comparar geometrias e armas (140 pixels hoje remapeados), depois avançar
itens/atores restantes e a rota integral da STG1A. Não avançar STG2A.

`py_compile` das oito ferramentas e `git diff --check` passaram. Nenhum
build/teste ficou ativo. Medição final 161458/258400 (62,48%): o pedido
posterior do usuário foi publicar este checkpoint e encerrar, portanto não
foi aberta uma nova sessão de desenvolvimento. O reempacotamento completo
dos efeitos antigos não foi executado por ausência de `build/sfx/` e SciPy;
o empacotador incremental foi executado e seu resultado validado no GX.

## STG1A: ataques e dash nativos, prioridade e desaceleração — 11 de dezembro de 2026

Continuação do pedido “Continue a de.onde parou”, no mesmo checkout,
HEAD `f2711e794d8908bec6260e6bf2adf33236716886`, sem subagentes. Não houve
commit nem push. Preservados `dist/`, saves, BIOS e todos os não rastreados.

O Beetle PCE executou 205 quadros nativos em `native-actions-r2/`, com
ataque carregado à direita, ataque rápido, dash à direita, caminhada à
esquerda e ataque carregado durante a desaceleração. Os bytes das rotinas
retail conferem com a CDRAM: faixa 2, INDEX 01 225, payload `[16,2064)`,
overlay setor 32, MPR2 `$80`. II libretro 1 vira HuC `$02`; RUN+DOWN
libretro `$28` vira `$48`. Carga máxima 43, espada 23 updates, projétil
carregado 23, rápido 7, dash 32. A fonte começa com carga 20; a espera
até o primeiro ataque garante carga completa nos dois alvos.

A imagem anterior passou 167/204 quadros. Corrigidos em `stage1a_state.c`:
prioridade SAT do projétil sobre o corpo e continuidade da desaceleração
durante a espada. O ataque à esquerda revelava até três pixels de erro,
além da caminhada residual atrasada. O piscar oculta somente o jogador.

Imagem isolada `build/pce_parity/native-actions-build-r1/native.cue`, US/NTSC,
54 faixas. ISO SHA-256
`bc49dba7473912bc854b43beda2e80c0e7dd935bef0a049929015714dfda1675`.
Os 25 arquivos ISO9660 conferem; somente `stage1a.mmd` mudou frente à
`native-audio-r2`. SPX idêntico, 57.196 bytes e margem de 148 bytes.

- Ações: 204/204 updates com geometria, máscara da arma, posição/dano/vida
  do projétil, VRAM e vídeo após conversão declarada. RGB nativo exato em
  151 quadros; os outros 53 têm 7.405 pixels remapeados no conjunto, até
  140 por quadro. Não é paridade de cor sem perdas.
- Dano: 46/46, 24 quadros ocultos, 11.646 pixels opacos. Caminhada 4/4,
  2.231 pixels. Contatos 2846/2936, HP 24→22→20, sem pausa nos 90 updates.
- Áudio de contato: preload/retrigger íntegros, correlações com referência
  filtrada 0,95734/0,95245, diferenças de início −0,907/−0,658 ms.
- Dash com HP de diagnóstico: inimigo 20→17, jogador 24 HP e timer zero.

Relatórios `actions-native.json`, `contact-native.json`, `walk-native.json`,
`contact-audio.json`, capturas `actions-r1/`, `contact-r1/`, `dash20-r1/`.
Reprovação anterior preservada em
`native-audio-r2/actions-baseline-comparison-r1.json`.

Os dois núcleos funcionam diretamente no WSL Ubuntu-24.04. Docker ficou
em Created; nenhum serviço foi reiniciado. A build usou o mesmo compilador
da imagem `megacd-build`, exportada para chroot isolado, conforme
`build/pce_parity/build_native_actions_r1.sh`. Só o módulo esperado mudou.
Uma instalação alternativa das ferramentas Ubuntu foi iniciada, mas não
foi usada na build. Comandos, limites e evidências em
`docs/stg1a-native-actions.md`.

Pendentes: dash à esquerda junto à parede, troca de direção durante a
espada, ataques aéreos/agachados, gates de carga, áudio nativo de ataque,
demais atores e rota integral. Não foram repetidos CITY45000, coleta
presente e dash de HP 2 nesta imagem. Não avançar desenvolvimento STG2A.
Próximo replay: `1=left,2=idle,25=run+down,26=idle`, 85 quadros, da mesma
entrada PCE. Comparar o limite esquerdo e a recuperação com GX; não
aplicar o limite X=16 apenas pela nota histórica sem confirmar no nativo.

`py_compile` das ferramentas novas e `git diff --check` passaram.
Contexto medido em 155133/258400 (60,04%): concluir processos e transferir
a execução, preservando as alterações locais e a regra de 60%.

Antes da transferência, a instalação alternativa Ubuntu terminou com exit0,
os contêineres de teste foram removidos e todas as sessões de comando foram
coletadas. Nenhuma build/captura/instalação ficou ativa. Medição final
163220/258400 (63,17%); a etapa após o limiar concluiu os escritores e a
documentação. Handoff em
`build/pce_parity/handoff-stg1a-native-actions-validated-20261211.md`.

## STG1A: limite esquerdo, direção durante ataque e carga — 11 de dezembro de 2026

Continuação no mesmo checkout, sem subagentes, HEAD `f2711e794d8908bec6260e6bf2adf33236716886`.
Sem commit/push. Preservados `dist/`, BIOS, saves e todos os não rastreados.

Corrigidos e aceitos no PCE nativo/GX:

- Dash e recuperação à esquerda limitam X a 16; a fração só é zerada ao
  cruzar a borda. O primeiro alvo reprovava 53/84 quadros.
- Direção muda durante a espada sem acelerar. Direção+II no mesmo update
  dispara para o lado novo; a onda existente conserva seu sentido.
  O primeiro alvo reprovava 68/159 quadros. O bloqueio de aceleração inclui
  o update final da animação, antes de o original limpar o flag.
- O dash mantém a fração de posição, recarrega no primeiro update após
  terminar e permite golpe carregado exatamente ao chegar à carga 43.
- O projétil é retirado ao cruzar X=−16 na borda esquerda. O comparador
  interpreta o Q4 assinado e conserva o word bruto no relatório.
- RUN+DOWN com carga 25 ou 42 não inicia dash; com 43 inicia. II durante
  o dash é ignorado. A rejeição mantém o agachamento, usando o padrão
  nativo 656 já presente como asset 20. A imagem r1 errava esses dois
  quadros; r2 corrige a pose sem alterar os bancos gráficos.

As rotinas de controle, limite e descarte conferem com a faixa 2 retail,
INDEX 01 225, payload `[16,2064)`, overlay 32, MPR2/MPR3 `$80/$81`.
Novas coordenadas centralizadas em `RomProvenance`. Fontes completas:
`native-left-dash-r1`, `native-turn-attack-r1`, `native-controls-edge-r1`,
`native-charge-gates-r1`, além da sequência anterior `native-actions-r2`.

Imagem final `build/pce_parity/native-controls-build-r2/native.cue`, US/NTSC,
54 faixas. SHA-256 da ISO
`ba955adf6f01df83fc18ac1ef38f5d9d54525452afb26991a6a58c21a56ff107`.
25 arquivos ISO9660 conferem; somente `stage1a.mmd` mudou. SPX idêntico,
57.196 bytes, 148 livres, sem alteração de linker ou mapa de memória.

`validate_native_controls_r2.py` terminou com exit 0 e
`validation-complete.json`. Os cinco replays passam 84/84, 159/159,
204/204, 204/204 e 109/109: total 760/760. RGB nativo exato em 581 quadros;
os demais mantêm a perda de arma: 24.514 pixels remapeados, até 140/quadro.
Isso não comprova paridade integral da STG1A, cena inteira ou áudio de espada.

Dano com/sem coleta: 46/46, 24 ocultos e 11.646 pixels; caminhada 4/4 e
2.231 pixels nas duas rotas. O comparador de jogador passou a filtrar os
bancos `[837,1253)`, pois o ícone de coleta compartilha sua paleta e gerava
25 pixels extras na máscara. A reprovação foi preservada na r1.
Coleta 2577, contatos 2846/2936, HP 24→22→20 e 90 updates sem pausa.
Áudio com/sem coleta passou, correlações filtradas 0,95734/0,95245 e erros
−0,907/−0,658 ms. Dash 2→0 e 20→17 com jogador em 24 HP/timer zero.
CITY repetiu 45.000 quadros, capítulos 13–19, salas 0–6, dois confrontos,
paletas, rolagem e os seis campos de inventário transferidos.

Compilação via chroot da imagem original, script `build_native_controls_r2.sh`.
Comparações no Python 3.13 Windows; núcleos no WSL Ubuntu-24.04. Duas
tentativas WSL falharam na conexão e recuperaram após `/bin/true`.
A primeira execução do validador parou por NumPy ausente no Linux depois
de concluir a primeira captura; esta foi preservada e comparada no Windows.
Log final `native-controls-build-r2-validation-r3.log`. Docker intacto.
O verificador específico do viewer SGDK exige S001 e não se aplica à
campanha; a validação final verifica os 25 arquivos e entradas reais da
campanha, mantendo essa distinção.

Pendentes: ataques aéreos/agachados, crouch esquerdo/em movimento, gates
de saída do dash e entradas simultâneas, som nativo da espada, demais
atores/itens e rota integral. Não avançar desenvolvimento da STG2A.
Próxima captura proposta: 145 quadros, mesma entrada, script
`1=idle,25=down+II,26=down,55=idle,80=I,81=I+II,82=I,98=idle`.
Comparar com a imagem final antes de alterar poses, colisão ou VRAM.

O contexto atingiu 156167/258400 (60,44%); foram concluídos os testes e
escritores já iniciados. Nenhum processo de teste/build permanece ativo.
Handoff em `build/pce_parity/handoff-stg1a-native-controls-20261211.md`.

## STG1A: ataques agachados/aéreos e pouso — 11 de dezembro de 2026

Continuação no mesmo checkout, sem subagentes, commit ou push. HEAD
`f2711e794d8908bec6260e6bf2adf33236716886`; todas as mudanças anteriores,
não rastreados, `dist/`, BIOS e saves foram preservados. Docker não foi
reiniciado e não houve desenvolvimento STG2A.

Implementados disparo no ar, espada agachada/aérea, salto e queda com
armadura nativa, tempos por fase vindos da ROM e troca de postura que
preserva o contador naquele update. Corrigidos DOWN durante a sustentação
do salto, pouso no update seguinte ao movimento e o frame de salto no chão
quando a espada termina depois de pousar. Os três replays novos passam
502/502 updates: 144, 179 e 179. Reprovações anteriores foram preservadas.

`pack_stg1a_native_postures.py` confere dez descritores do banco `$84`
com SAT nativo e a armadura completa com o disco, payload `$36000`.
Tabelas de jogador em `$96000`; faixa 2, INDEX 01 225, payload `[16,2064)`.
O banco novo usa `[644,772)`, 128 tiles de uma reserva antiga de 192;
tile vazio 836, ações, itens, Type 2 e tabelas VDP permanecem preservados.
Manifest/proveniência em `native-posture-assets-r1/manifest.json`.

Imagem final em `build/pce_parity/native-postures-build-r3/native.cue`.
ISO SHA-256 `50dabe4fc6a4f68785ccae6cb4778fe9dcf78dac31def495714564611c2dd1d5`.
25 arquivos ISO9660 conferem; somente `stage1a.mmd` mudou frente à imagem
de controles. SPX idêntico, 57.196 bytes, 148 livres. Build por
`build_native_postures_r3.sh`, com `wsl -d Ubuntu-24.04 -u root` e o chroot
original. Comparadores com `py -3.13` Windows; emuladores no WSL.

A bateria final `validate_native_postures_r3.py` terminou com exit 0,
`ALL CHECKS PASSED` e `validation-complete.json`. Os oito replays passaram
1.262/1.262 updates; 932 quadros RGB exatos, 44.386 pixels de arma remapeados,
até 140 por quadro. Dano com/sem coleta 46/46, caminhada 4/4 nas duas rotas,
áudio de contato, dash HP2/20 e CITY45000 passaram na imagem final. Nenhum
processo ficou ativo. As revisões r1/r2 também concluíram suas regressões,
mas falharam nos novos casos de transição, preservados como evidência.
`git diff --check` e `py_compile` das ferramentas alteradas passaram.
Handoff: `build/pce_parity/handoff-stg1a-native-postures-20261211.md`.

Contexto chegou a 155543/258400 (60,19%). Após o limite, somente fechamento
da validação já iniciada e documentação. Detalhes e comandos em
`docs/stg1a-native-actions.md`. Para reduzir a demora nas próximas etapas,
validar primeiro o replay que motivou a correção e reservar a bateria
completa para a imagem final estável.

Próximo caso: gates de RUN+DOWN durante salto e na saída do dash, incluindo
II simultâneo. Capturar 180 updates nativos, todos os estados 0..180, da
entrada `input/room3-entry/frame-0030.state.gz`, em pasta nova, com:
`1=idle,25=I,30=I+run+down,31=I,45=idle,75=run+down,76=idle,106=II,107=run+down+II,108=idle,150=II,151=idle`.
Comparar com r3 antes de alterar código. Ainda pendem áudio nativo da
espada, limites com câmera rolando, demais atores/itens e rota integral.
Não afirmar paridade integral STG1A.

## STG1A: fechamento de dash e sustentação do salto — 12 de dezembro de 2026

Continuação no mesmo checkout, sem subagentes. Base
`f2711e794d8908bec6260e6bf2adf33236716886`. O usuário pediu
“Apos esse encerre e suba pro git”: encerramento após a validação final,
sem iniciar outra etapa. A publicação reúne as alterações acumuladas de
ações, controles, posturas nativas e as correções desta continuação.

Corrigidos o bloqueio do dash no ar, II no primeiro update após o dash,
II após rejeitar um dash sem carga, reinício da caminhada após agachar em
movimento e sustentação do salto. O contador nativo começa em 18; soltar
I o zera, enquanto DOWN com I mantido o preserva. Ao liberar DOWN, a
velocidade volta a −5 mesmo depois de começar a queda. As condições e o
contador conferem com a ROM e com quatro novos replays nativos.

Imagem final: `build/pce_parity/native-dash-gates-build-r3/native.cue`.
ISO SHA-256 `91ce06060c336be95afc8a67c8dd76463c95e7e5e4c88f821580b16de49f1057`.
25 arquivos ISO9660 conferem; só `stage1a.mmd` mudou frente à imagem
de posturas r3. SPX idêntico, 57.196 bytes, 148 livres. Não houve alteração
de linker, nova conversão gráfica ou mudança dos bancos de VRAM nesta etapa.

`validate_native_dash_gates_r3.py` terminou com exit 0 e
`ALL CHECKS PASSED`. Doze replays: 1.958/1.958 updates, 1.561 RGB exatos,
53.766 pixels de arma remapeados, até 140 por quadro. Dano com/sem coleta
46/46, caminhada 4/4 nas duas rotas, áudio de contato, dash HP2/20 e
CITY45000 passaram. CITY visitou salas 0–6, venceu dois confrontos e
verificou o inventário transferido. Os testes específicos foram executados
primeiro; a regressão completa foi rodada uma vez, na imagem final.

Reprovações preservadas: imagem de posturas r3 passou 78/179 e 90/249 nos
novos testes de dash; gates r1 passou 140/179 e 217/249; gates r2 passou
os três casos curtos, mas 116/149 na retomada depois do início da queda.
Na imagem final os quatro novos casos passam 696/696.

Detalhes, scripts de entrada, comandos e limites em
[stg1a-native-actions.md](stg1a-native-actions.md). O
[resumo verificável](evidence/stg1a-native-actions-2026-12-12.json) acompanha
o checkpoint; capturas completas e ferramentas auxiliares de build/validação
ficam em `build/pce_parity/`. `py_compile` e `git diff --check` passaram.
Nenhum processo de build/teste ficou ativo. BIOS, saves, arquivos locais
alheios à etapa e `dist/` foram preservados; Docker não foi reiniciado.

Pendentes para uma próxima solicitação: áudio nativo da espada, limite
direito/câmera, ataques durante contato, demais atores/itens e rota integral
STG1A. Não afirmar paridade integral ou arma sem perda de cor. Nenhum
desenvolvimento STG2A foi iniciado e não há continuação automática após
este encerramento solicitado.

## Campaign branch history

## Retomada — paleta da sala 2 e Mednafen nativo — 5 de dezembro de 2026

Branch `checkpoint/2026-12-01-frames`, base `7d4b6b6`. O arquivo de usuário
`dist/valis3_mcd.json` já estava modificado e foi preservado. Os novos artefatos
estão em `build/stg1a-room2-pal-audit-20261205/`.

O checkpoint do marcador de 4 de dezembro foi superado pelo diagnóstico da
pilha registrado mais adiante naquele dia. Reanalisei as capturas instrumentadas
`stg1a-room2-palette-trace-r6` e `stg1a-room2-palette-stack-r7` com os ELFs e
símbolos de seus respectivos builds; os módulos estão presentes nos ISOs e os
endereços relevantes foram confirmados com `m68k-linux-gnu-nm`. Nos dois, a
cópia envia as 64 palavras corretas à cache `$FFFB80`. O diagnóstico altera
intencionalmente o índice 63 para `$003F` depois do envio. Na pilha antiga,
as 13 palavras 51–63 permanecem corretas até o desenho dos sprites de roteiro
e são sobrescritas durante `stage1a_draw_event_sprites`; com a pilha em
`$FFF500`, as 13, inclusive o marcador, sobrevivem ao desenho e ao VBlank.
O SP antigo começava em `$FFFD00` e invadia a cache. A realocação em
`game/src/stage1a_init.s` já estava integrada ao checkout; não era necessário
reaplicá-la. `tools/inspect_stg1a_palette_trace.py` reproduz a leitura dos
dumps em `trace-diagnostics.json`.

Compilei a árvore atual US/NTSC em `md-current/valis3.iso`, SHA-256
`2B3C9CBC1C2467FE66E12A31EC5B88FB9F52C49CF86AC8628A35E5840A312C97`, com
MMD, ELF e símbolos exportados do mesmo build. Genesis Plus GX registrou
59,923 Hz e 320×224. O teste
`tools/test_stage1a_room2_palette.py` partiu de uma cópia da BRAM: no tick 607
a cache já contém as 64 palavras tardias e o CRAM ainda contém a paleta
anterior; no tick 608 ambos conferem em 64/64 entradas, como também nos ticks
609–616. O teste usa o CUE e os símbolos da pasta `md-current`, verifica que
MMD e recurso de paleta pertencem ao ISO, e não altera `dist/`.

Para a referência nativa usei Mednafen 1.32.1 com o disco japonês, partindo do
estado STG1A fornecido. A gravação avançou diálogos e gameplay por comandos
gravados; é a execução normal do jogo, sem substituir sua CPU ou VBlank. O
observador de VCE/SAT apenas lê o estado ao fim do quadro. O quadro nativo 1461
da segunda gravação alinha as nove entradas SAT do update sintético 608; o
estado salvo após 1462 quadros reproduz as 256 palavras SAT e as 512 palavras
VCE do observador. Os padrões dos nove sprites também conferem em 5.888/5.888
índices de pixel entre a VRAM nativa e a sintética. No frame nativo, as 256
entradas VCE de sprites conferem com a tabela do programa; no fundo conferem
243/256. A comparação verifica
3.900/3.900 pixels opacos dos nove sprites na própria imagem Mednafen antes de
compará-los com o Mega CD.

No quadro NTSC 3022, que apresenta os sprites do update 608, os quatro sprites
PCE SAT 0–3 (paleta 5) conferem em 942/981 pixels opacos. As 39 diferenças
usam as duas cores VCE `$082` e `$086`, ausentes dos índices opacos das quatro
linhas CRAM do port. Os cinco sprites PCE SAT 4–8 (paleta 0) conferem em
2.543/2.919. As 376 diferenças caem em linhas que pedem 352 pixels de sprites,
acima do limite H40 de 320; ao desativar o limite **somente no emulador de
diagnóstico**, o mesmo grupo chega a 2.919/2.919. Esse controle não é uma
solução válida para o hardware. A build normal mantém o limite ativo.

A comparação anterior de fundo foi preservada: com HUD e retângulos SAT dos
dois sistemas excluídos e normalização por cor, os updates sintéticos PCE
608–611 contra os quadros NTSC 3022–3025 dão 38.368/38.368 pixels em cada
par. Porém, ao aplicar a mesma máscara e normalização ao quadro nativo
Mednafen 1461, alinhado pelos sprites, o fundo mede 22.257/38.368 (58,01%):
a imagem nativa tem cenário visivelmente diferente. Assim, os 100% anteriores
valem para a referência sintética, não para o fundo de gameplay nativo.
`tools/compare_stg1a_room2_live.py` gera os relatórios e a imagem
`comparison-final/comparacao-atores.png`; o controle sem limite está em
`comparison-unlimited-control/`.

Para repetir a leitura das capturas instrumentadas e a validação NTSC usando
os artefatos locais, execute em PowerShell (cada saída precisa ser nova):

```powershell
$audit = 'build/stg1a-room2-pal-audit-20261205'
py -3 tools/inspect_stg1a_palette_trace.py `
  --before-game build/stg1a-room2-palette-trace-r6/game `
  --before-ram build/stg1a-room2-palette-trace-r6/vdp-recapture-fullroute/ram_3518.bin `
  --after-game build/stg1a-room2-palette-stack-r7/game `
  --after-ram build/stg1a-room2-palette-stack-r7/vdp-recapture-fullroute/ram_3518.bin `
  --output "$audit/trace-repro.json"
py -3 tools/test_stage1a_room2_palette.py `
  --core build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll `
  --system build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us `
  --cue "$audit/md-current/valis3.cue" --artifacts "$audit/md-current/game" `
  --bram build/stg1a-area4-full-20261205/ntsc-audit/events-clean-us-bios-r3/area-3-control-save/scd_U.brm `
  --palette game/res/gfx/stage1a_room2_script_pal_late.bin --output "$audit/md-repro"
py -3 tools/compare_stg1a_room2_live.py `
  --pce-state "$audit/native-at608/ending.mc0" --pce-image "$audit/native-gameplay/frame_1461.png" `
  --pce-trace build/stg1a-room2-replay-20261204/pce-script-vram-trace.json `
  --pce-vram build/stg1a-room2-replay-20261204/pce-script-vram-snapshots/frame_0608.vram `
  --pce-frames build/stg1a-room2-replay-20261204/pce-edge-updates `
  --runtime-report "$audit/md-repro/report.json" `
  --palette game/res/gfx/stage1a_room2_script_pal_late.bin --output "$audit/comparison-repro"
```

Próxima ação: caracterizar o scroll/mapa de fundo do quadro nativo 1461 e a
diferença em relação ao replay sintético; reduzir a largura de sprites por
linha sem perder cores nem fundo e repetir a comparação com o limite H40 ativo.
Os updates de dano 348–355 e os atores fora da rota continuam pendentes. Não
marcar STG1A como completa nem avançar a revisão para STG2A enquanto essas
diferenças permanecerem abertas.

## 2026-12-05 — fundo nativo 1461 e orçamento H40 da sala 2

O fundo divergente vinha da câmera: o replay sintético anterior fixava o
scroll vertical em 56 e exportava só 32 linhas do BAT, mas a captura Mednafen
no update 608 usa scroll 312 e outras linhas do mesmo mapa. A tabela de câmera
do trace, convertida de 12.4 para pixels e acrescida de 8, reproduz esse scroll
e sua inversão posterior. A sala usa agora um mapa de 64×64 células com 40
colunas preenchidas, linhas deduplicadas e o HUD fixo na Window. O padrão
`VDP_PL_H64` do SDK local define o bit 3, embora o VDP use os bits 4–5 para a
altura: o runtime escreve o bit correto (`0x10`) explicitamente. Os dois mapas
ocupam `$C000–$DFFF` e `$E000–$FFFF`; os bancos dinâmicos de atores foram
removidos dessas regiões e o verificador independente de VRAM não aponta
sobreposição. Os arquivos sintéticos antigos foram preservados como referência.

Os pacotes de atores anteriores e posteriores à troca recortam células
transparentes em volta de cada camada, sem mudar os pixels opacos. No trace
completo da build US/NTSC, o GPGX com limite real habilitado observou todos os
updates 1–1027 em 1.256 quadros: pico de 15 sprites e 312 pixels por linha,
sem exceder os limites H40 de 20 e 320. Antes, a própria cena atingia 368
pixels por linha; no quadro 1461 as linhas problemáticas pediam 352.
Na SAT de origem o tipo 20 precede o 19 nos 704 updates em que ambos aparecem;
o port tinha a ordem invertida. Com a prioridade corrigida, os updates 703 e
704 passaram de 1.029/1.034 e 941/961 para 1.034/1.034 e 961/961 pixels
opacos de atores, respectivamente. Outros oito pontos também foram checados
contra a rasterização nativa em `native-r4-actor-priority/report.json`.

A build isolada é `build/stg1a-room2-live-fix-20261205/native-r4-build/valis3.iso`
(SHA-256 `6930CE9F3153F481B62FD45A5455EF0487AC53F39A7996164D2BFE0A83C77BE7`),
com `stage1a.mmd` e símbolos correspondentes na mesma pasta. Em
`native-r4-samples/report.json`, cache da BIOS e CRAM conferem nas 64 entradas
nos ticks 608–616. No par Mednafen 1461/Mega CD 3008, os nove sprites de
origem e seus padrões conferem, e os grupos SAT 0–3 e 4–8 têm respectivamente
981/981 e 2.919/2.919 pixels opacos exatos com o limite de sprites ativo.
As cores `$082` e `$086`, antes ausentes, têm representação exata.

Na comparação direta de RGB quantizado para os três bits do hardware, os
quadros Mednafen 1461–1464 e os updates 608–611 conferem em **38.880/38.880**
pixels elegíveis de fundo cada. Excluem-se as 49 primeiras linhas (HUD e
alinhamento de raster) e os retângulos dos sprites dos dois sistemas. O
painel `native-r4-comparison/comparacao-fundo.png` identifica as áreas
excluídas em cinza. A comparação sintética anterior foi reexecutada na build
original em `previous-comparison-recheck/`: continua 38.368/38.368 nos quatro
pares. Na nova build, a imagem sintética com scroll fixo não é mais a mesma
posição do cenário; não se deve usar seu novo percentual como se fosse um
retrocesso do fundo nativo. A distribuição em `dist/` não foi alterada.

A amostragem adicional em `native-r4-sample-comparison/report.json` confirma
100% de fundo nos pontos testados dos updates 639–987, incluindo a inversão
da câmera. Não demonstra 100% durante a cena inteira: por exemplo, os updates
300 e 500 conferem em 26.564/39.840 e 28.733/38.912 pixels; os updates 1005
e 1020 têm 38.566/41.440 e 41.926/44.800. Antes de 608, os snapshots
sintéticos usados pelo empacotador ainda incluem mapa e paleta que diferem da
captura nativa, e o relatório de geração já registra quantização nas fases
384 e 512. As diferenças finais também precisam de investigação. O HUD é
excluído da métrica: a referência mostra TIME 285 e o port, TIME 300. Os
updates de dano 348–355, atores fora da rota e execução PAL permanecem sem
validação. A transição para a sala 3 chegou a ser executada; a imagem final
está em `native-r4-samples/harness/frame_3649.png`.

Para regenerar os recursos e repetir as verificações a partir dos artefatos
existentes, use novas pastas de saída. Estes comandos registram a build de 5 de
dezembro; a geração da build atual foi substituída pela seção seguinte, e o
empacotador antigo grava suas saídas em `legacy-native-pack/` por padrão:

```powershell
$fix = 'build/stg1a-room2-live-fix-20261205'
$audit = 'build/stg1a-room2-pal-audit-20261205'
$trace = 'build/stg1a-room2-replay-20261204/pce-script-vram-trace.json'
py -3 tools/pack_stg1a_room2_native.py
py -3 tools/pack_stg1a_room2_late_events.py --native --trace $trace --output-dir "$fix/repro-packer"
py -3 tools/pack_stg1a_room2_early_events.py
py -3 tools/test_stage1a_room2_palette.py `
  --core build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll `
  --system build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us `
  --cue "$fix/native-r4-build/valis3.cue" --artifacts "$fix/native-r4-build/game" `
  --bram build/stg1a-area4-full-20261205/ntsc-audit/events-clean-us-bios-r3/area-3-control-save/scd_U.brm `
  --palette game/res/gfx/stage1a_room2_native_pal_late.bin `
  --frames 3650 --dump-vdp --audit-all-script --capture-ticks 301,501,641,704,705,728,1006,1021 `
  --output "$fix/repro-runtime"
py -3 tools/compare_stg1a_room2_live.py `
  --pce-state "$audit/native-at608/ending.mc0" --pce-image "$audit/native-gameplay/frame_1461.png" `
  --pce-trace $trace --pce-vram build/stg1a-room2-replay-20261204/pce-script-vram-snapshots/frame_0608.vram `
  --pce-frames build/stg1a-room2-replay-20261204/pce-edge-updates `
  --native-frames "$audit/native-gameplay" --runtime-report "$fix/repro-runtime/report.json" `
  --palette game/res/gfx/stage1a_room2_native_pal_late.bin --output "$fix/repro-comparison"
py -3 tools/compare_stg1a_room2_samples.py `
  --movie "$audit/native-gameplay/capture.mov" --observer "$audit/native-observed/observer.bin" `
  --trace $trace --runtime-report "$fix/repro-runtime/report.json" `
  --samples 300:1153,500:1353,640:1493,727:1659,1005:1937,1020:1952 `
  --output "$fix/repro-samples"
py -3 tools/compare_stg1a_room2_samples.py `
  --movie "$audit/native-gameplay/capture.mov" --observer "$audit/native-observed/observer.bin" `
  --trace $trace --runtime-report "$fix/repro-runtime/report.json" `
  --samples 703:1556,704:1557 --sprite-vram-snapshots build/stg1a-room2-replay-20261204/pce-script-vram-snapshots `
  --require-exact --require-actors-exact --output "$fix/repro-actor-priority"
```

Os geradores produziram 14 recursos e cabeçalhos idênticos em uma segunda
execução; o conteúdo usado na compilação foi conferido contra os arquivos do
workspace. O contexto isolado e o Dockerfile para refazer a build US/NTSC
estão em `native-build-context/`. Próxima ação: caracterizar os mapas e cores
dos pontos pré-608 e do fim da rolagem contra VCE/VRAM nativos, sem alterar a
referência 1461–1464 nem a auditoria H40.

## 2026-12-06 — fundos dos updates 300, 500, 1005 e 1020 e TIME

Branch `checkpoint/2026-12-01-frames`, commit `7d4b6b6`; as modificações e os
arquivos não rastreados preexistentes continuam no checkout. A distribuição
`dist/` não foi substituída. A build US/NTSC isolada é
`build/stg1a-room2-bg-hud-20261206/r4-build/valis3.iso`, SHA-256
`62D0478DF1DF81A6D337B7D5649791B31A07F4E304BC371571F9DEE97954D4BA`;
MMD e símbolos da própria build estão em `r4-build/game/`.

O Mednafen 1.32.1 reproduziu o filme de entrada anterior com observação somente
de leitura da VRAM, SAT, VCE e RAM ao fim de cada quadro. As 1.501 amostras
600–2100 conferem em SAT e VCE com o observador anterior. Uma segunda execução
independente gerou a mesma captura SHA-256
`2FC01786413F9B7DC38B81F6D71D7EE0801765654E8BB6838DD5FE6A73368482`.
Os updates sintéticos 1–1026 foram alinhados pela SAT nativa; há uma pausa de
diálogo no update 705, que precisa ser levada em conta na correspondência dos
quadros. A reconstrução direta da VRAM/VCE nativa reproduziu todos os pixels
elegíveis nos cinco pontos investigados, incluindo o quadro 1461.

Nos updates 300 e 500, os mapas antigos vinham de snapshots sintéticos que não
continham todas as linhas de cenário exibidas; no 500, a paleta antiga ainda
quantizava cores do fundo. Nos updates 1005 e 1020, 2.874 pixels usavam três
entradas animadas da VCE (`3`, `4` e `14`) que o port tratava como estáticas.
O novo empacotador usa as linhas visíveis de 38 estados do BAT nativo,
reproduz essas três entradas na CRAM por update e distribui as cores dos atores
e do cenário sem sobrepor seus slots. Os oito caracteres além do recorte de
256 pixels permanecem pretos, como na build anterior. As trocas atualizam só
linhas que diferem no plano inativo; no teste, os ticks 1–1026 ocuparam 1.027
quadros de vídeo, contra 1.048 na build anterior.

Comparação exata em RGB de três bits, com HUD e retângulos dos sprites
excluídos (`final-background/report.json`):

| Update | Antes | Depois |
| --- | --- | --- |
| 300 | 26.564/39.840 | 39.840/39.840 |
| 500 | 28.733/38.912 | 38.912/38.912 |
| 1005 | 38.566/41.440 | 41.440/41.440 |
| 1020 | 41.926/44.800 | 44.800/44.800 |

Os quadros nativos 1461–1464 continuam em 38.880/38.880 pixels de fundo cada;
os grupos de atores do quadro 1461 continuam em 981/981 e 2.919/2.919.
Outros 21 pontos de fundo e dez de atores foram comparados em `final-extra/` e
`final-actors/`. O teste de CRAM usa a tabela animada no tick correspondente e
confere as 64 posições com a cache, inclusive nos quatro pontos e na troca 608.
A auditoria registra 1.028 quadros durante os ticks 1–1027, sem duplicar o tick
terminal já na sala seguinte: pico de 15 sprites e 312 pixels por linha, sem
estouro H40. `tools/check_vdp_vram_layout.py` também passou para os bancos,
Window, SAT, H-scroll e ambos os mapas de 64 linhas.

O TIME de referência fica congelado em 285 durante esta sequência. Seus três
dígitos foram extraídos da captura nativa e alinhados ao raster do Mega CD:
192/192 pixels nos quatro pontos e no quadro 1461 (`final-hud/report.json`).
**Escopo:** o valor é o do replay capturado; o formato atual de checkpoint não
armazena um relógio geral, portanto o HUD ainda não implementa uma contagem
variável para outras rotas ou saves. No update 7 persiste uma diferença de
flash no cenário: 41.229/43.264 pixels tanto na build anterior quanto na nova.
Ela é anterior a esta alteração. PAL, dano 348–355 e atores fora da rota seguem
sem validação; não marcar STG1A como completa.

Para repetir a captura, gerar os recursos e validar a ISO com seus símbolos,
use diretórios de saída novos. A imagem Docker base é local e os arquivos de
disco, firmware e filme de entrada são os já usados neste checkpoint:

```powershell
$fix = 'build/stg1a-room2-bg-hud-20261206'
$audit = 'build/stg1a-room2-pal-audit-20261205'
$trace = 'build/stg1a-room2-replay-20261204/pce-script-vram-trace.json'
.\tools\capture_stg1a_room2_native.ps1 -Output "$fix/native-repro-2"
py -3 tools/pack_stg1a_room2_native_timed.py --observation "$fix/native-repro-2/native-observations.bin"
py -3 tools/pack_stg1a_room2_late_events.py --native --trace $trace --output-dir "$fix/repro-actors"

# Compilar uma cópia isolada do game atual e exportar ISO/MMD/símbolos.
$ctx = "$fix/repro-build-context"
New-Item -ItemType Directory -Path $ctx | Out-Null
Copy-Item game "$ctx/game" -Recurse
@'
FROM megacd-build
COPY game /work/game
WORKDIR /work/game
RUN mkdir -p build disc && make clean && make all REGION=US VIDEO=NTSC
'@ | Set-Content "$ctx/Dockerfile" -Encoding ascii
docker build --network none -t valis-stg1a-bg-hud-repro "$ctx"
$cid = docker create valis-stg1a-bg-hud-repro
try {
  $out = "$fix/repro-build"
  New-Item -ItemType Directory -Force "$out/game/build", "$out/game/disc" | Out-Null
  Copy-Item 'build/stg1a-room2-live-fix-20261205/native-r4-build/valis3.cue' "$out/valis3.cue"
  docker cp "${cid}:/work/game/valis3.iso" "$out/valis3.iso"
  docker cp "${cid}:/work/game/disc/stage1a.mmd" "$out/game/disc/stage1a.mmd"
  docker cp "${cid}:/work/game/build/stage1a.mmd.elf.sym" "$out/game/build/stage1a.mmd.elf.sym"
  docker cp "${cid}:/work/game/build/ipx.mmd.elf.sym" "$out/game/build/ipx.mmd.elf.sym"
} finally { docker rm $cid | Out-Null }

py -3 tools/test_stage1a_room2_palette.py `
  --core build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll `
  --system build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us `
  --cue "$out/valis3.cue" --artifacts "$out/game" `
  --bram build/stg1a-area4-full-20261205/ntsc-audit/events-clean-us-bios-r3/area-3-control-save/scd_U.brm `
  --palette game/res/gfx/stage1a_room2_native_pal_late.bin `
  --dynamic-track game/res/gfx/stage1a_room2_native_colors.bin `
  --dynamic-meta game/res/gfx/stage1a_room2_native.json --frames 3550 `
  --audit-all-script --capture-ticks 301,501,1006,1021 --output "$fix/repro-runtime"
py -3 tools/compare_stg1a_room2_samples.py `
  --movie "$audit/native-gameplay/capture.mov" --observer "$audit/native-observed/observer.bin" `
  --trace $trace --runtime-report "$fix/repro-runtime/report.json" `
  --samples 300:1153,500:1353,1005:1937,1020:1952 --require-exact --panels `
  --output "$fix/repro-background"
py -3 tools/compare_stg1a_room2_live.py `
  --pce-state "$audit/native-at608/ending.mc0" --pce-image "$audit/native-gameplay/frame_1461.png" `
  --pce-trace $trace --pce-vram build/stg1a-room2-replay-20261204/pce-script-vram-snapshots/frame_0608.vram `
  --pce-frames build/stg1a-room2-replay-20261204/pce-edge-updates `
  --native-frames "$audit/native-gameplay" --runtime-report "$fix/repro-runtime/report.json" `
  --palette game/res/gfx/stage1a_room2_native_pal_late.bin --output "$fix/repro-1461"
py -3 tools/compare_stg1a_room2_hud_time.py `
  --movie "$audit/native-gameplay/capture.mov" --runtime-report "$fix/repro-runtime/report.json" `
  --samples 300:1153,500:1353,608:1461,1005:1937,1020:1952 --output "$fix/repro-hud"
```

Os 12 binários e cabeçalhos gerados foram reproduzidos byte a byte. Próxima
ação: implementar e validar um relógio de campanha persistente e investigar o
flash de fundo do update 7, sem alterar as comparações nativas que agora passam.

## 2026-12-06 — investigação do relógio persistente e do flash

Branch `checkpoint/2026-12-01-frames`, HEAD `7d4b6b6`; permanecem as alterações
e os arquivos não rastreados do checkpoint anterior, incluindo `dist/valis3_mcd.json`.
Nenhum recurso do jogo foi alterado nesta investigação. O relógio da campanha
continua pendente: `CampaignItems` ocupa 48 bytes e a versão 3 do checkpoint
usa 48 bytes de inventário em um bloco BRAM de 64 bytes; compatibilidade com
checkpoints anteriores e comunicação IPX/sub-CPU devem ser preservadas antes
de adicionar armazenamento e atualização do contador.

O flash do update 7 foi localizado com a captura nativa validada anteriormente:
os 2.035 pixels divergentes são de VCE 3 (1.171 pixels, valor `$020`) e VCE 4
(864 pixels, valor `$070`). No Mega CD, eles aparecem respectivamente nas
posições de paleta 1:7 (757) e 2:7 (414), e 1:3 (771) e 2:4 (93). Esses slots
são compartilhados e não devem ser alterados sem verificar os outros pixels e
atores. A rotina atual só aplica a trilha de cores animadas após o update 9.
Diagnósticos reproduzíveis: `build/stg1a-room2-bg-hud-20261206/flash_probe.py`
e `flash_slots.py`. Próxima ação: verificar o compartilhamento dos quatro slots,
empacotar a fase inicial com cores independentes se necessário, implementar um
formato de relógio compatível com os saves antigos, e repetir as comparações
nativas, a persistência após reinício e a auditoria H40. Ainda não há correção
nem validação final para esta solicitação.

### Continuação: compartilhamento e espaço em BRAM

Confirmei que sobrescrever os quatro slots do flash diretamente corromperia
pixels que já estão corretos. Em CRAM 23, 906 dos 1.663 pixels elegíveis já
conferem; em CRAM 39, 408 de 822; em CRAM 19, 204 de 975; e em CRAM 36,
17.117 de 17.210. O cálculo está em
`build/stg1a-room2-bg-hud-20261206/flash_slot_sharing.py`. É necessário criar
variantes de tile ou alocar slots independentes para as entradas VCE 3 e 4.

Correção da nota anterior: embora o inventário ocupe todos os seus 48 bytes,
o bloco de checkpoint v3 deixa livres os bytes 60–61, antes do CRC nos bytes
62–63. Dois bytes podem transportar um valor de relógio, mas `read_scene`,
`stage_inventory`, `write_scene` e o protocolo IPX/sub-CPU ainda precisam de
uma extensão compatível com v1–v3 e validação de gravação e restauração. Não
foi feita alteração no jogo nem executado teste de persistência nesta etapa.

## 2026-12-12 — clarão da sala 2 e relógio persistente da STG1A

Branch `checkpoint/2026-12-01-frames`, HEAD `7d4b6b6`. O trabalho local anterior
continua no diretório, inclusive o JSON já modificado de distribuição, a
documentação e os recursos da STG1A ainda fora do Git. As mudanças desta etapa
incluem o empacotador nativo, gráficos, HUD, IPX/SPX, saves e testes. A ISO
experimental fica em `build/stg1a-clock-flash-20261212/r5-build/valis3.iso`,
SHA-256 `f3b18825d1f5da3d99a555d3117814dc7a5f5957fba4af4194a5eb463a34e010`.
Usar `valis3.cue` da mesma pasta para as faixas WAV. O disco em `dist/` foi
preservado.

- O mapa inicial usa CRAM 25/27 e 40/41 para VCE 3/4. A deduplicação de
  sprites idênticos reduziu a introdução de 72 para 30 tiles. O fundo agora
  ocupa 142 tiles a partir de 837. O update 7 passou de 41.229 para
  **43.264/43.264** pixels elegíveis. Contra a build anterior mudaram só
  2.035 pixels nesse quadro e nenhum nos dois vizinhos. As 14 amostras de
  fundo, os quatro fundos 1461–1464 e os dois grupos de atores de 1461
  passaram. O teste de CRAM distingue a paleta já enfileirada no cache do
  BIOS no tick 9 da paleta ainda exibida. Duas execuções reproduziram as
  capturas e a auditoria H40 de 1.028 quadros, com máximos de 15 sprites e
  312 pixels por linha. Os dois layouts da VRAM passaram em `r5-vram.log`.
- O IPX mantém o relógio em $FFF532, após os 48 bytes do inventário. Um
  sétimo bloco de comunicação transfere os ticks. O formato v3 grava
  ticks + 1 nos bytes 60–61 sob o CRC existente. Zero identifica a ausência
  do contador antigo. A migração usa 300 s ou 285 s para um save antigo
  posicionado na sala 2, conforme a captura nativa. O teste C compilado com
  MSVC /std:c11 passou para v1–v3, CRC, valor inválido e tempo esgotado.
- A contagem foi ligada à STG1A nas salas 0 e 3 (áreas 1 e 4), a 60 updates
  por segundo. A pausa nas salas 1 e 2 e o reinício em 300 ao perder uma
  vida são decisões baseadas na gravação. O contador satura em zero, sem
  impor uma penalidade ainda não confirmada. Outras fases transportam o
  valor nos saves, sem avançá-lo. A sala 1 conserva a composição anterior
  com o HUD coberto pelo plano A. As demais barras do HUD ainda vêm dos
  mapas estáticos. A Window em $F000 nas salas 0 e 3 evita que o cenário
  esconda o TIME. A primeira tentativa duplicou o 300 atrás dos dígitos.
  A r5 removeu essa cópia e passou nas comparações dos próprios pixels.
- O teste de reinício real em dois processos Genesis Plus GX US/NTSC
  restaurou 16.173 ticks nas salas 0 e 3 e preservou o inventário em ambas.
  Foram 12 capturas de TIME variável com 192/192 pixels cada e mais seis
  do replay congelado em 285. A posição física dos arquivos BRAM muda
  durante a gravação, então o teste verifica o número de sequência e CRC.
  Os 11 arquivos produzidos pelo empacotador foram reproduzidos byte a byte.

Para repetir, usar a receita Docker de 06/12 com a árvore atual, ou os
artefatos r5, e diretórios de saída novos. Os relatórios estão em
`build/stg1a-clock-flash-20261212/` nas pastas `r5-background`, `r5-hud`,
`r5-1461`, `r5-clock`, `r5-clock3` e `r5-verify`.

```powershell
$fix = 'build/stg1a-clock-flash-20261212'
$out = "$fix/r5-build"
$audit = 'build/stg1a-room2-pal-audit-20261205'
$base = 'build/stg1a-area4-full-20261205/ntsc-audit'
$common = @('--core','build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll',
  '--system',"$base/system-clean-us",'--cue',"$out/valis3.cue",
  '--artifacts',"$out/game",'--bram',"$base/events-clean-us-bios-r3/area-3-control-save/scd_U.brm")
foreach ($room in 0,3) {
  py -3 tools/test_stage1a_clock.py @common --room $room --movie "$audit/native-gameplay/capture.mov" `
    --output "$fix/recheck-clock-$room"
}
py -3 tools/test_stage1a_room2_palette.py @common --frames 3550 --audit-all-script --dump-vdp `
  --palette game/res/gfx/stage1a_room2_native_pal_late.bin `
  --dynamic-track game/res/gfx/stage1a_room2_native_colors.bin `
  --dynamic-meta game/res/gfx/stage1a_room2_native.json `
  --capture-ticks 2,3,4,5,6,7,8,9,10,11,301,501,1006,1021 --output "$fix/recheck-runtime"
```

Pendência independente identificada em `test_title_menu_integration.py`.
O menu e o Continue na mesma sessão passaram. O teste parou ao detectar
silêncio na cena selecionada aos 48 s, tanto na r5 como no disco anterior
`build/stg1a-room2-bg-hud-20261206/r4-build/valis3.cue`. Ver `r5-title.log`
e `baseline-title.log`. Os 54 caminhos do CUE existem e o WAV da faixa
24 contém sinal. A causa do silêncio ainda precisa de investigação.

Próxima ação na STG1A — medir a transição da sala 1 para a 2 com o relógio
variável, delimitar o início da pausa pelo TIME nativo e revisar o HUD da
sala 1 sem alterar a linha de paleta compartilhada com o Type 16. Verificar
também a cadência PAL e a condição de TIME zero antes de declarar paridade.
Não promover esta ISO de teste para a distribuição.

## 12 de dezembro de 2026 — chão da STG1A e da STG2A

A branch `checkpoint/2026-12-01-frames` continua em `7d4b6b6`, alinhada ao
upstream no início da revisão. A árvore mantém as edições locais de TIME,
campanha, recursos nativos e documentação. Esta revisão acrescentou ajustes
de câmera, colisão, retorno após perder uma vida, mapas e testes. Os binários
novos incluem `stage1a_room1_window.bin` e `stage2_state_floor.bin`.
Trabalho local sem commit. A distribuição em `dist/` ficou intacta nesta revisão.

[Disco de teste US/NTSC r6](../build/stg1a-stg2a-floor-20261212/r6-build/valis3.cue)
com ISO SHA-256 `0a402e6dd72f88ea32d76ee73868775ddc88ab1e67bd840071a307fc9323b847`.
O diretório `build/stg1a-stg2a-floor-20261212/` contém os resultados abaixo.
Os atalhos `play-genesis/Fase 1.cmd` e `play-genesis/Costa.cmd` iniciam
partidas de teste no Genesis Plus GX com saves separados.

- STG1A usa as seis linhas de HUD acima do mapa. Em repouso e andando, o
  último pixel da bota aparece em Y=199 e o telhado começa em Y=200.
  A sala 1 carrega a paleta após o mapa e usa uma janela de HUD própria.
  A câmera da sala 3 usa os últimos 64 pixels do cenário também na margem
  direita de H40. Na saída, o jogo restaura os registradores e zera a
  rolagem. A r2 deixava a costa 48 pixels abaixo da posição correta.
- STG2A usa a mesma tabela de 1.024 alturas para a arte e para a colisão.
  As rampas de 1 para 4 unem os patamares visíveis do protótipo nas duas
  lacunas do mapa. Essas ligações são uma aproximação. A troca das metades
  do plano A preserva o trecho visível nas emendas. A r3 trocava a encosta
  um quadro antes da câmera. A segunda tela da cachoeira mantém a borda
  na mesma linha da primeira.
- Perder uma vida travava o 68000 ao agrupar escritas em endereços ímpares.
  A r6 grava separadamente os bytes do estado de morte e dos poderes.
  O percurso da fase 1 até a costa volta a responder após o reaparecimento.
- `tools/test_stage_floor_alignment.py` passou nas 39 verificações em
  `r6-feet.log`. O mesmo teste detectou os erros das versões r2 e r3 nos
  quadros 4490 e 4662. Em `r6-legacy/`, uma cópia de save de teste com
  X=632 e Y=160 voltou em Y=96 e a descida para a esquerda funcionou.
- `tools/test_stage_physics_integration.py` passou nas 122 verificações em
  `r6-final-stage_physics_integration.log`. O teste de Continue no ar agora
  observa até o quadro 2340 para incluir a aterrissagem após a abertura
  do vídeo em 2318. O teste exige a altura exata do chão. Passaram também
  `test_stage_slide_integration.py`, `test_stage1a_clock.py` nas salas 0 e 3
  e os 1.028 quadros de `test_stage1a_room2_palette.py`.
- `build/stg2a-audit-20261205/drive_us.py` chegou à floresta. Em
  `r6-coast/frames.json`, a personagem e os inimigos vivos mantiveram a
  altura prevista nos 745 quadros visíveis da costa e nos 240 da cachoeira.

Próxima ação — conferir em PAL o mesmo percurso, inclusive o alinhamento
nas trocas de câmera. Comparar as duas ligações da costa com uma travessia
contínua do PC Engine antes de considerar o relevo definitivo. Permanecem
as pendências anteriores de CD-DA, TIME zero e cadência do relógio.

## 12 de dezembro de 2026 — controle e evidência da primeira travessia

A revisão local m2 em `build/stg1a-stg2a-floor-20261212/` mantém a branch
e o commit da r6. Na STG1A, as áreas 1 e 4 respondem à direção desde o
primeiro update, com parada ao soltar a seta. A área 2 mantém a aceleração
do evento. As passadas do telhado usam o ciclo de cinco poses e os dois
quadros aéreos. Na costa, na cachoeira e na floresta a tabela PLAYER_POSES
amplia os atores fornecidos para nove poses e segurar B estende o salto.
O ajuste de resposta é experimental. Em NTSC passaram os testes de física,
deslize, relógio, paleta e alinhamento (`m2-wrap.log`). As capturas
`m2-motion1` e `m2-motion18` mostram o salto curto e o longo. O lançamento
local usa `play-movimento/` e `m2-build/valis3.cue`.

O núcleo PCE Fast rejeitou o mc0 direto. O estado compatível
`build/stg2a-audit-20261205/pce-path-842/s0000.bin` funcionou com
`drive_pce.py`, 110 quadros, eventos `36:a:22 20:right:65`.
Ver `pce-gap/frames.json` e os quadros 0019, 0058, 0074 e 0100.
A primeira lacuna e os dois patamares confirmam que a rampa da m2
precisa ser substituída. Próxima ação — registrar a trajetória da câmera
e os limites de colisão em coordenadas de mundo, conferir os gatilhos
dos atores e itens em passagens com e sem coleta e repetir até o chefe.

## 12 de dezembro de 2026 — rota de teste entre fases, M5 US/NTSC

Correção de identificação pelo jogador — a sala azul com a figura de manto
é o terceiro cenário da Stage 3. O save `states/*.mc3` usado para a imagem
contém `STG2C` em CDRAM $A000. Esse é o identificador interno. O teste
M5 atravessa módulos de fases diferentes e não valida o final da fase 1.
O chefe da fase 1 e a sequência original até ele continuam por identificar.

Branch `checkpoint/2026-12-01-frames`, HEAD `7d4b6b6`. Edições locais
anteriores preservadas. A M5 altera o desenho do chefe e os testes do
percurso. [Disco local](../build/stg1a-stg2a-floor-20261212/m5-build/valis3.cue)
com SHA-256 da ISO `b4f8c5d1b98b9cda32df657dac9dd224073150a864d04f711463e9af3c33168b`.
O atalho `play-movimento/Fase 1.cmd` carrega a M5 na próxima execução.

### Medições na origem

Em `build/stg1a-stg2a-floor-20261212/`, os relatórios `floor-0.json`,
`floor-1.json` e `floor-3.json` usam `probe_stg1a_floor.py --step 8`.
Os testes de queda sobre o código residente do PC Engine encontraram Y=208
em 95 de 95 pontos do telhado e 32 de 32 pontos da saída. Na segunda área,
14 de 29 amostras tiveram suporte. Entre X mundial 2184 e 2296 as 15
amostras caíram. A área de transformação é uma sequência programada.

### Percurso do protótipo

`tools/test_stage_combat_integration.py --mode progress --from-roof` usa o
controle desde o menu. Resultados de `roof-all5/events.json` e memória da
campanha. Os quadros indicam a entrada do módulo, antes da exibição completa.
Os itens são os definidos em `stage_pickups.h`. Os bits indicam consumo
do ponto de coleta e podem também ser definidos quando uma caixa expira.

| Trecho | Quadro | Itens configurados |
|---|---:|---|
| Telhado e saída | 2540, início do controle | poder, MP grande, fogo |
| Costa | 4423 | poder, cura, MP pequeno |
| Cachoeira | 5035 | velocidade, recuperação, MP grande |
| Floresta | 5342 | fogo, MP pequeno, vida |
| Masmorra | 5664 | gelo, cura, MP grande |
| Chefe | 6224 | recuperação, MP pequeno, trovão |

A luta terminou em 7503 com 8 HP da personagem. STAGE3A abriu em 7643.
O retorno à costa em 8020 gravou um checkpoint com CRC válido.
O teste do chefe agora lê os símbolos da build. A M2 parava ao combinar
os campos da lista de sprites em uma palavra no deslocamento ímpar 3.
A M3 ainda lia a janela em D000 enquanto os medidores estavam em A000.
A M5 fixa o endereço e exibe a personagem durante a introdução.
`m5-boss2.log` confirma os 16 pontos de dano, 1319 pixels do chefe,
203 da chama e os dois medidores completos.

Próxima ação — seguir a fase 1 no PC Engine a partir do telhado, registrar
as transições reais e identificar o chefe dessa fase antes de avançar.
Em separado, medir a primeira lacuna da costa no PC Engine com a rota
`pce-gap`, substituir a rampa e atualizar o percurso com salto. Faltam
confirmar as posições e gatilhos originais dos itens e inimigos e o padrão
de ataques do chefe. A travessia do protótipo testa a continuidade da
campanha, sem estabelecer equivalência dessas tabelas com o PC Engine.

## 12 de dezembro de 2026 — rota nativa STG1A até o chefe do letreiro NEC

Branch `checkpoint/2026-12-01-frames`, HEAD `7d4b6b6`, árvore local preservada.
Novos dados em [stg1a-rooftops.json](stg1a-rooftops.json), script
`tools/trace_stg1a_rooftops.py` e modo opcional no observador nativo.
A M5 e a distribuição continuam como estavam. A rota anterior até STG2C
não serve como verificação do final da Stage 1.

[Visualizador local de 3.928 quadros](../build/stg1a-rooftops-20261212/stage1.html).
Os quadros 2023–5950 vêm do filme do Mednafen. O observador leu RAM, SAT
e paleta a cada quadro a partir de 1950 e VRAM a cada oito. As duas
execuções deram os mesmos 71.705.732 bytes de observação e o mesmo JSON.
Em `build/stg1a-rooftops-20261212`, ver `boss1/capture.mov`,
`boss1/live.bin`, `route.json`, `repro/live.bin` e `repro.json`.

A câmera tem Y=512 e percorre X=0 a 1792. A sala ocupa 2048 pixels.
O marcador de borda $21DC no BAT dá o perfil visual. Cada tripla indica
X inicial inclusivo, X final exclusivo e Y local da âncora dos pés.
Os vãos começam em 480, 768, 864, 960 e 1056 e medem 32 pixels cada.
A colisão exata junto às bordas ainda requer comparação por trajetória.
A sonda estática de sala 3 que encontrou apenas Y=208 omitiu o trecho
após a primeira parede. O controle salta em X=248 e passa por baixo das
placas com RUN+DOWN. Os tipos 4 surgem em X=1560 e 1688. No quadro 3845,
a personagem está em X=1833 e os tipos 8 e 9 aparecem diante do letreiro.
O chefe usa capa roxa e lança esferas. Há contato visual no quadro 5230
e reinício na sala 4 no quadro 5396. Os testes fight2 e fight3 não
confirmaram vitória. Pontos de itens ainda não confirmados.

Para repetir, usar o Mednafen 1.32.1 com o patch de lote em
`build/stg2a-scroll-transition-20261205/mednafen-src` e a instrumentação
em `build/stg1a-rooftops-20261212/observer`. O disco fica montado somente
para leitura. Com `$d='build/stg1a-rooftops-20261212'` executar

```powershell
py -3 tools/trace_stg1a_rooftops.py movie build/stg1a-room2-pal-audit-20261205/native-gameplay/input.mcm "$d/repro.mcm"
# Executar a gravação por 5950 quadros com STG1A_ROOFTOPS=1 e STG1A_OBSERVATION=/capture/live.bin
py -3 tools/trace_stg1a_rooftops.py measure "$d/repro/live.bin" "$d/repro.json"
```

Próxima ação — substituir na versão de teste a saída temporizada em X=242
pelo avanço sobre o primeiro degrau. Validar o salto, a câmera, a queda
e o primeiro vão antes de seguir. Usar os dados da captura nativa. Manter
a sala do chefe de STG2C separada.

## 2026-12-12 — STG1A T4 no Genesis Plus GX US/NTSC

Branch checkpoint/2026-12-01-frames. Build isolada em build/stg1a-rooftops-20261212/t4-build/valis3.cue. SHA256 da ISO 6AF104FB0AA429953EA3A9EA2DC20223A830749FD104EE9A78442C752FAE03A0. Atalhos play-genesis/Fase 1.cmd e Telhados.cmd na mesma pasta de trabalho, saves separados.
Regenerar com py -3 tools/pack_stg1a_rooftops.py build/stg1a-rooftops-20261212/boss1/live.bin. Perfil em docs/stg1a-rooftops.json. Trecho de 2048 px com cinco vãos, duas placas, deslize para baixo+B e chefe diante do NEC. A cena azul apontada pelo usuário pertence à Stage 3, cenário 3.
play4/route.json chegou à costa no quadro 5797. tools/test_stage_combat_integration.py --mode progress --from-roof passou em full4b com 12300 quadros, chefe de 16 HP derrotado, 18 flags do protótipo e CRC da BRAM. tools/test_stage_floor_alignment.py passou em floor4e com continuidade da campanha, respawn e teste independente das duas trocas de plano na costa. Usar o core e sistema US da auditoria anterior e --artifacts t4-build/game.
Pendências de fidelidade incluem temporização e dano, poses e paletas, inimigos e localização dos itens. A costa ainda é protótipo. PAL e console físico não validados nesta revisão.

### 2026-12-12 — T6, ações nos telhados

Build isolada stg1a-rooftops-20261212/t6-build, SHA256 76EA54D0CCB9E5AEB87F5714435E3ED51C8639E540520A6726E8ACD04F7177A5. Atalhos em play-t6. Mesmo comando de empacotamento da T4, agora gera também stage1a_roof_actions.bin com padrões transformados e conserva os índices da paleta 5. O empacotador usa a ordem de stage1a_action_assets.h do action-hurt-r4. Arco de salto dos inimigos medido nos quadros 2210–2251. Fogo composto com duas fases e direção. Preparação da esfera e avanço lento do chefe ainda aproximados.
Genesis Plus GX NTSC passou em play6, full6 e floor6b. Conferidos quadros 4525, 5198, 5210, 5453 e 5575. O teste de retorno agora localiza a perda de vida em RAM. Primeiro retorno observado em 6238. Não houve validação PAL ou em console físico.

### 2026-12-13 — T8, golpe baixo e aéreo nos telhados
Referência visual https://www.youtube.com/watch?v=1zJoRvwnnX0&t=528s para a espada no ar e barra de carga. As oito poses vêm dos descritores locais $86F8 a $8772 e da VRAM transformada. Mesma regeneração da T6, com stage1a_roof_poses.bin e stage1a_roof_poses.h. Slots de dano 18 e 19 agora espelham os de slide. O medidor da espada mostra carga em dez passos. Reação de dano também para os atores dos telhados. Onda baixa reduzida para 32 px e tempos das poses aproximados.
Build stg1a-rooftops-20261212/t8-build SHA256 6E2F6F2F517AD66023A01319753A0B94E9C056D95F577E1AFBC29548C409B74F. Atalhos em play-t8. US NTSC passou em poses8 (tools/test_stg1a_roof_poses.py), play8, floor8 e full8. Sem validação PAL ou em hardware físico.

### 2026-12-13 — T11, inimigos e chefe dos telhados

Referência visual https://www.youtube.com/watch?v=1zJoRvwnnX0 em 8m31s e 9m18s–9m24s. A temporização fina vem de boss1/live.bin. Chamas nos quadros 2407 e 2467, centro em Y 123 na primeira plataforma. Órbita de 64 quadros extraída de 4872–4935. Lançamentos em 4997 e 5093. O intervalo posterior varia na captura. O port repete 96 atualizações, usa dois disparos por lado e troca de lado a cada 512 atualizações. Retorno dos saltadores, movimento entre extremos e duração do clarão são aproximações. O mesmo empacotador agora gera stage1a_roof_motion.bin. A arena reaproveita a VRAM dos inimigos em nove transferências de VBlank.

Build isolada build/stg1a-rooftops-20261212/t11-build, ISO SHA256 692A3B8A1F90798E70909EBED09D280BBA31E6A267A3E1ECC5121C160E12A40B. Testes NTSC Genesis Plus GX passaram em motion11 (tools/test_stg1a_roof_motion.py), floor11, poses11 e full11. play-t11/Chefe.cmd reproduz a rota até o quadro 5433 com saves separados. PAL e hardware físico sem teste.

### 2026-12-13 — T14, estrelas e magias
Build isolada build/stg1a-rooftops-20261212/t14-build, ISO SHA256 1FBD05EC1255D4AE7AB87895676A06ACD03A50DEB66996DF2C98ACAD1B0B4034. play-t14/Telhados.cmd usa tools/stg1a_pointer.py com o símbolo roof_pointer desta build para entregar coordenadas de clique ao jogo. O controle usa espada para coletar e cima+C para lançar, M no launcher. Doze estrelas SAT 962, recompensas provisórias em rotação, 8 MP por estrela, custos 4/3/6. As estrelas reaparecem após perder vida. Efeitos novos e durações aproximadas.
Corrigida sobreposição dos tiles 1216–1228 com poses de dano, prioridade de animação, passagem do ataque para slide e escrita desalinhada ao matar o primeiro inimigo. Testes US NTSC magic14test2 (tools/test_stg1a_magic.py), sword14, full14, motion14, poses14 e floor14. Sem teste de PAL ou aparelho físico.

### 2026-12-13 — T15, recompensas dos telhados
Build US NTSC t15b-build, SHA256 BCB197CEBD37DB82198EA4F160AC4544762A173758566C747D5120DF3F4B09C2. play-t15/Telhados.cmd. Slots PCE $0EE7, $0EF3, $0EFF. O tipo 11 em x680 revelou o padrão 1004 no replay probe2600 quadro 2613. Fixado esse resultado, sem confirmar variação. Sem fogo inicial nos telhados. A quinta estrela equipa fogo. Ícones convertidos da VRAM. Coleta imediata com ícone flutuante. Disparo triplo desenhado por aproximação ao vídeo em 9m21, custo mantido em 4 MP. Gelo e raio fora desta sequência.
Genesis Plus GX passou magic15final, motion15, poses15, full15 e floor15. Sem teste PAL ou hardware.

### 2026-12-13 — T16, fogo da STG1A
t16-build US NTSC B8E229FCCE4779C13E2DB749B75C3ADD9C4B4AD353CEDD16C78694B68B4AF22D. play-t16/Telhados.cmd.
Referência do vídeo em 9m21. Replay local fire16d/live.bin com MP inicializado em 24 no quadro 2791 apenas no emulador de teste. RAM $038E caiu para 20, 16, 12 e 8 nos quadros 2820, 2890, 2960 e 3030. Tabela $4956 confirma 4. SAT 2821/2825/2829/2857, quatro chamas em 2874, padrões 846 e 876. Regenerar com tools/pack_stg1a_rooftops.py usando boss1/live.bin e fire16d/live.bin. Curva, alcance, seleção de alvo e dano por chama aproximados. Testes Genesis Plus GX magic16final, floor16, motion16, poses16 e full16. Sem validação PAL ou hardware.

### 2026-12-13 — T17, perseguição e dano do fogo
t17-build US NTSC A744EB4A01E2D88E8E32E85611CDD2A12ACB71D5AAB709150FEB16CC1C88A947. play-t17/Telhados.cmd.
boss17/live.bin é um replay PCE de teste com HP, MP e fogo preparados em 4810. $0709 caiu de 80 a 0 em 20 impactos de 4, $04FC marcou 10 quadros. Rotinas $6673, $7A34 e $6295. Modelo de direção aplicado às posições nativas de 5074 a 5493 acertou 854 de 878 passos individuais. Próxima ação é investigar as diferenças no instante de recuperação e no movimento do chefe. Mantida proporção de dano físico anterior. full17 ainda esperava 16 HP. full17final passou com 80 HP. Passaram magic17final, motion17, poses17 e floor17. Sem PAL ou hardware.

### 2026-12-13 — T18, aproximação e perseguição
t18b-build US NTSC F81FA0A10034CFAECFA61584A6B683A8CCE5F9858CE8DD7FFF0F50C3A693D71B. play-t18/Telhados.cmd. Vídeo 9m17–9m27. boss18 e pass18 mostram avanço em Q4 até 80 px e repetição de 87 quadros. jump18 mostra inversão após passar pela personagem. Avanço à direita por simetria. tools/check_stg1a_fire_trace.py com boss17/live.bin reproduz 878/878 decisões isoladas usando as posições nativas. T18 passou magic18b, motion18bfinal, poses18bfinal, floor18bfinal e full18bfinal. Sem PAL ou hardware. Próxima investigação é o intervalo sem chefe visível aos 9m22. Não reproduzido nas rotas locais, sem teleporte programado.

### 2026-12-13 — T19, desaparecimento e diálogos
t19c-build US NTSC B354C25996277C1BB903DC32A11A194360DB273BFE0FFE1CD784914D54AABDF2. play-t19/Fase 1.cmd e Chefe.cmd. Usar os WAV aNN.wav no mesmo diretório do CUE. As referências longas com ../../ no CUE experimental anterior deixavam a voz muda no Genesis Plus GX.
Vídeo 7m31–8m15, 9m09 e 9m19–9m25. cast19/live.bin mostrou o contador de dano $2916, decisão por fase do contador $22D0 na rotina $82C2, piscar de 60 atualizações, ocultação 5218–5337, retorno na borda. T19 usa a idade do chefe para a fase e a borda oposta à personagem em vez do sorteio do PCE. Próximo passo é comparar o sorteio de lado e a alternativa de deslocamento com outros replays. Seis páginas adaptadas em português. Iniciar com cima pressionado durante a primeira caixa ou entrada na arena pula a respectiva conversa nas rotas automáticas. Start pula, A/C avançam páginas. Faixa 23 japonesa antes do combate, 27 na luta. Conferidos storyt19c, speech19c/audio.wav, magic19c (duas ocultações completas), motion19c, floor19c, poses19c e full19c. Sem teste PAL ou console físico. Dados de cor da sala 2 compactados por índice, regenerar com pack_stg1a_room2_native_timed.py.

## T20c, 2026-12-13, STG1A US NTSC

Local build/stg1a-rooftops-20261212/t20c-build, play-t20. ISO SHA256 30EFD64E25447CA7A4B5C8F5A3BC6F738DA6192CF4AA2E477CD999BEF72C8C6F. No dist replacement.
Reference 1zJoRvwnnX0 at 9m24 shows a right return, cast19 a left return. Seed CA4C at 4868 and PCE 8336/7A06 bit 20 drive side selection. Fixed seed and simulated update count may differ from other runs.
Story12 after clear. Odd LZ4 offsets need byte loads on 68000 (T20 stopped at 132 decoded bytes, T20c rescuet20c frames 6400/6900/7950 show Yuko and Cham, audio at 106 s, coast at 10100).
Genesis Plus GX magic20c verifies 12 remote opens then physical collection, power 1 through 3, 4 MP, release 54, hidden 120, left edge and 20 hits. Cast feet use walk Y minus 8. Room zero crate changed to health. Sword growth and +1 damage per upgrade are tuning choices.
death20c frame 4366/4374/4382 shows the composite fire16d burst. First beetle shares roof sprites. Hurt and defeat use pitched PCM hit variants. Motion20, poses20, floor20e and full20c passed. Separate character audio and exact enemy AI parity still need checking.

## T21d, 2026-12-13, STG1A US NTSC

build/stg1a-rooftops-20261212/t21d-build SHA256 296C99A3B50AA4E1A5C8F56D9D3B7C11ECA3766A5085818D9911BD67AB46313B. Local play-t21. No dist replacement.
YouTube could not reopen. Used previous 8m31 comparison and native boss1/ fire16d/ logs. Guard volleys at 2472/2532 and 2781/2841, 3px every other tick, third flame SAT pose from 2410. Guard contact 3, flame 2. Shared 90 tick recovery at $24EB. Beetle patrol and dive SAT 2176..2224, changing floors 2948..3100, sign stops 1615 and 1586.
sound21b replays boss1/input.mcm in valis-voice19 at 48000 Hz for 3600 frames, pce.cddavolume 0. HP at $238D drops at 2234. All eight local states have 8D8D23A90D203C7C at $A763. Same PSG sample, no evidence of character variants there. pack_city_sfx.extract_hurt then main. Shortened generic impact to 160 ms to fit 3 banks after SPX overflow. soundcheck21d correlation .917/.914 for hits at 4362/4543, silent during recovery 4618.
motion21d, poses21d, floor21d, full21d and magic21d passed. Next compare other playable characters in a native switch replay and test enemy reactions on reverse traversal.

## T22, 2026-12-13, STG1A US NTSC

build/stg1a-rooftops-20261212/t22-build ISO 9BEEB31ADA612CF24E48A5A1F7F2B310E4D2D75D1BE7EF5D87A03EF07CAB7483, play-t22. Disc track 22 (PCE 38) repeats on STG1A entry and continues between rooms. tools/check_stg1a_audio.py verified music22/audio.wav at 44, 75 and 187 seconds including repeat.
PCE valis-voice19 with CD-DA volume zero and stg3a_additional.mc4. hurt22a0 hold right from 10, Yuko hit 23. cham22wait Run 5..8, Cham active 68 and hit 486. hurt22a2 Run 5..8 and 165..168, right from 335, Valna active 228 and hit 348. Character $2378 and HP $238D verified. Correlations to sound21b frame 2234 exceed .99 for all three. Keep shared effect 0D. No new character switch implemented in port.
motion22, poses22, full22, magic22 and floor22d passed. Sample first visible boots at 2525 after CD startup and roof at column 4 instead of black seam at 5. Next check reverse traversal and BGM after resume.

## T23c, 2026-12-13, STG1A US NTSC

build/stg1a-rooftops-20261212/t23c-build, play-t23. ISO SHA256 348FC56A3DC14DA1055E6AED11216450B3259AA8EEB2A2789A5109DDBD2B72A3. Dist unchanged. A+C or T cycles the party on the ground in room 3, including the arena. First stage only, available early for testing. Shared HP, inventory and equipped fire. Switch duration 128 ticks with actor change at 64. IPX loads PARTY.BIN into FF1000..FF8FFF before STG1A. Tiles 837..996 are shared by mutually exclusive walk sets.
Native valis-party23 observer captures from mc9, mc4, mc3 with attack at tick 3 in party23a0..2. Walk and special poses in chwalk23, walk232 and val23b. Run tools/pack_stg1a_party.py before pack_city_sfx.py. Native SAT pieces remapped to MD colors. The parallel pair of Valna shots shares a collision test and the diagonal shot has its own. Shared movement physics and approximate special poses, damage and charge. No per-character save field.
partytest23e validated hero cycle, split trajectories, natural death after pickup and both masks cleared. Attack correlations with 48 kHz native mix excluding CD-DA measured .850 Cham, .788 Valna, .799 Yuko, timing within a frame. movetest23 inspected stride, jump, air attack and slide. floor23d, poses23c, motion23c, magic23c and full23c passed. Next trace Valna's native damage by individual bolt and compare spell poses, then evaluate later modules separately.

## T24 - 2026-12-13 - STG1A roof party and homing
Isolated build/stg1a-rooftops-20261212/t24-build and play-t24. No dist update.
Native party23a1, air240/242, slide241/242, spell241/242 and v24p0..2. Pack 32 records per alternate actor, 47104 bytes FF0800..FFBFFF. Whip center +/-44 and radii 28x20 at feet -33/-17/-27. Charged Valna 2+2, upgraded adds 4 diagonal. Uncharged 2 or 3+3. Separate Q4 collision slots. Guards 12 HP with scaled legacy sword/slide. Shared fire release 54 and cost 4 remain adaptations for alternate actors.
life24b fourth release 3083 still active at 5049. No timeout. boss17 trace 878 steering checks. homing24 four swords through 610 idle frames then flyer contact. partytest24 and party24pow verify shots, switch and respawn. movement24 reviewed aerial attacks and Valna slide. Larger bank changes disc timing, route menu start 2325. motion24b, poses24b, full24b, floor24d and magic24c pass. Three 120-frame vanish intervals returned right as predicted by seed and twenty 4-HP hits cleared boss. Remaining work includes native character-specific spell effects and validation outside room 3.

## T25c - STG1A roof spell variants
Isolated build/stg1a-rooftops-20261212/t25c-build, play-t25. US ISO SHA256 755C4A959A7B0C24375297C670601A72A656F0F7BC605A9218FB1A69609666E0. 261144 byte stage1a.mmd. Removed unused room 2/3 static maps from module, both have custom loaders. Run tools/pack_stg1a_party.py to compose palette 7 effects from native spell251/252 SAT. Input at 3. Cham release 29, recovery 46, 3 MP, +/-48 Q4. Native C4EA and C50B status branch, no direct HP loss. Valna release 72, recovery 89, 4 MP, 2 damage, reflected +/-59 and +/-24 Q4. spell25long2 active at 72..326. Adapted horizontal reflection for 320 wide screen, frozen palette uses existing line 1. Standard guard frozen 255, boss assumed 90 (native class mapping unverified).
tools/test_stg1a_spells.py --actor 1/2 guard25c1/2 validated RAM, cost, insufficient MP, release, freeze, recovery, damage, bounce and lifetime. homing25c, magic25c, poses25c, motion25c, floor25c, full25c passed. Variants use the rooftop magic pickup. Later stages and boss resistance need separate validation.

## T26b - STG1A star lifetime and rooftop lights
Isolated build/stg1a-rooftops-20261212/t26b-build ISO 7E8FEAB07D79F58E07B10D08F71DC3CB551FACE4F2C716E70AE361937912F24A, play-t26. No dist update. Native star7 slot at $ee7 changed $87 to $07 on 2160 when wave center reached 238 (star 248), SAT 962 to 1004 on 2161. star6 slot 1 $89 to $09 on 2338, blink from 2519 and gone on 2578 at $f24=240. Remove speculative immediate blade, retain pointer and independent party hit checks. Expired items stay unavailable until life reset without setting collection bits.
Run tools/pack_stg1a_lights.py after rooftop packing. boss1/live.bin palette 0 sky cycle 165, palette 4 sign channels 608/308/430. Genesis CRAM line 0 reserved for lights. Two bright sky shades merged. HUD/star moved to fixed palette. Removed redundant room 0 static BAT. T26 roof edge color check caught a blue substitution, fixed on T26b with line 2 slot 6. star26check timed wave, blink and expiry, magic26b all 12 pickups, floor26b, motion26b, poses26b, full26b pass. NEC at magic26b frames 5507, 5900, 6200. Next verify star collision limits for low and aerial attacks in native alternate party replays.

## T27b - rooftop hitboxes, return and rescue
build/stg1a-rooftops-20261212/t27b-build US NTSC SHA256 9A0A34AB90F06DCF3588EAA9795E0B1FC8197787C1E5DC743E7BCE8D12CCE2A9. play-t27. No dist change. y27p0..2 and low270..2 original traces. Yuko lifetime 23/31/39 charged, 7/15/23 quick. Whip centre at feet minus 17 low, 33 airborne, 27 standing. Corrected Valna quick bolt and pre-movement origin. Native boss1 HP 80 to 77 at 5120, 74 at 5226. No 5x scaling. Beetles return at walking speed after 51 ticks (boss1 2210..2262), later turns approximate. Original descent27 recording via valis-fire17 and boss17 input with prepared HP/MP. Death 5511, Cham falling 5805, lands 6093, transition 6289. Run pack_stg1a_party.py and pack_stg1a_rescue.py. Original SAT and palette for fall, landing and crouch. Explosion arrangement and approach adapted. Start skips rescue.
ranges27c0..2 and g27test0..2 (tools/test_stg1a_ranges.py --actor 0..2 with and without --guard), party27bd, magic27bc, motion27bc, poses27bc, full27bc, floor27bd, star27bc and chase27bc pass. Earlier short sword test route no longer kills the boss. Updated controller route charges, turns left after teleport and closes the gap, then reaches stage 2. Next compare return turning points on other rooftop ledges and PAL timing.

## T28b — 2026-12-13 — Stage 1A beetles

- PCE $8150 / $9E9B, phase $2776, timer $278F. Shared stage1a_beetle.h uses pre-move gap [-80,80), leap then three walking passes triggered at [-48,48). Minimum 354 updates. Added sign landings. T28 froze on unaligned word store, fixed in T28b with separate byte store.
- tools/check_stg1a_beetles.py matched all 2121 motion updates across six native sequences. GX NTSC tools/test_stg1a_ranges.py verify28b actors 0/1/2 passed, leaps at 4967 and 5338. motion/full/floor/poses/magic28b passed.
- build/stg1a-rooftops-20261212/t28b-build/valis3.iso SHA256 1738B955638EC836CDE9630EA8D9CA2E89407DE117E2154C01C6AF0F96422BFD. Launcher play-t28. Follow up on camera-dependent respawn after falling into gaps and PAL.

## T29b — 2026-12-13 — beetle returns after falls

- checkpoint/2026-12-01-frames at 2ad93d6. Local changes in four stage1a sources, two tests and this log. Existing build/dist and other local files preserved.
- PCE boss1 returns at 2586 and 3189. Camera bands [-55,-24] and [265,296] inferred from traces. Only falls rearm actors. Initial T29 froze at spawn, fixed with byte writes for odd motion address.
- check_stg1a_beetles.py 2349 checks, zero mismatches (2121 motion, 228 camera). GX NTSC verify29b actors 0/1/2 fall 5609, return 5610, next leap 5733, simulated lethal hit 5750 stayed dead. motion/full/floor/poses/magic29b passed.
- build/stg1a-rooftops-20261212/t29b-build/valis3.iso SHA256 202B8E4EBA0BE8B6AD7FDAE8F6E7AE544D132678B548EA8A91DA1A48BC9A24B9. Launcher play-t29. Next verify outer camera boundaries on reverse scroll and PAL.

### Next steps after T29b

1. Capture PCE room 3 while walking back after a fall at each gap. Record spawn X minus camera X, the return frame and facing. Sample one pixel inside and outside each inferred boundary (-55, -24, 265, 296), including stops and direction reversals.
2. Add these traces to tools/check_stg1a_beetles.py. Adjust beetle_return only where the new evidence differs. Check that each fall produces at most one active beetle per spawn and that walking back after a kill never revives it.
3. Run tools/test_stg1a_ranges.py for actors 0, 1 and 2 on Genesis Plus GX NTSC and PAL. Check both immediate and delayed returns and compare elapsed time across regions. The frame numbers above are NTSC only.
4. Recheck rooftop pickups, magic, boss and stage transitions if behavior changes. Record results, trace paths and the tested ISO hash here.

## T30b — 2026-12-15 — beetles on reverse scroll

- Branch checkpoint/2026-12-01-frames at 465cea8. Local edits in four stage1a sources, five tools and this checkpoint. Pre-existing build, dist, local disc and BIOS files left in place.
- PCE Mednafen captures under build/stg1a-rooftops-20261212. Regenerate inputs with py -3 tools/check_stg1a_beetles.py --movies <new-directory>. Replay those movies in valis-fire17 with STG1A_ROOFTOPS=1, STG1A_OBSERVATION=/capture/live.bin and the printed frame counts. back30a: 392 comes back at 2620. back30c: lateral release 2662 and returns at 2884/2916. back30e: 1192 returns on right at 3168. back30j: 440 active 2215, off right 2325, returns 2567 facing left. Spawn ids at $23C0 survive slot changes.
- PCE $55F4 verified camera tile columns -3,-2 and 17,18. $5BF7 releases a live actor outside [-64,320) on either axis, clearing bit 7 at $AA38+spawn. Death at boss1 frame 3524 left it set. T29b failed the controller test (negative30), continued tracking the second actor outside the screen. T30 fixed release but returned six frames early. T30b uses first beetle recoil instead of simultaneously applying walk for 31 updates (back30j 2396..2426). Re-timed controller fixtures after that impact.
- py -3 tools/check_stg1a_beetles.py --reverse then gcc -O2 check.c -o /tmp/check && /tmp/check < frames.txt in beetle_check (valis-fire17). 3475 checks, zero mismatches on recorded motion, spawn and exit tests. GX test_stg1a_ranges.py --reverse ntsc or --reverse pal --actor 0/1/2 passed (reverse30b*, reverseEU30b*). NTSC 4758 to 5110 matches PCE interval 352. PAL 4729 to 5022 (293 frames). Release just outside view at NTSC 4867 was one update earlier than PCE relative to first spawn. Next investigate Yuko fraction $238A on clearing the first step and reversing. Do not change the verified camera thresholds to compensate.
- NTSC ranges30b* passed (fall 5412, return 5413, lethal hit stays dead), motion30b, poses30b, magic30b, floor30b and full30b passed with pickups, boss, six transitions and BRAM. Full campaign PAL not tested. Launcher play-t30. SHA256 t30b-build/valis3.iso 1D75D53943544F9E5DF0B46831FFBA42BA6FA0C7CEFD5774EF561205BE211702 and t30bpal-build/valis3.iso 93BB2D4274950CF10A8967347B041EA00ADE0C38205C8D42AF6DD142E1EBE579.

## T31b — 2026-12-15 — English movie subtitles

- checkpoint/2026-12-01-frames, base 465cea8. T30b local changes retained. Added game/src/story_english.h, story_font.h, tools/test_story_subtitles.py and updated story.c. Existing local builds and dist preserved.
- Translated Japanese CD-DA 7/9/11/13/15/17/19 (disc tracks 6..12), 81 English cues in tenths of a second. Name spellings cross-checked against [the English manual](https://www.digitpress.com/library/manuals/genesis/valis%203.pdf#page=7) and [Valis III](https://en.wikipedia.org/wiki/Valis_III). Game dialogue windows and audio unchanged.
- H32 window map $B000, tiles 1280..1370, CRAM 63 white when previously empty. One or two rows at 208 or 192/208. Full-height shots use a black lower strip while the line is visible. T31 missed lines while decoding track 9. T31b checks after each upload and VBlank, with 0.4 s compensation for measured GX audio start lag (0.35..0.47 s).
- build/stg1a-rooftops-20261212/t31b-build/valis3.iso US NTSC SHA256 85BFCB7DB2FEC8E4BB4C877875B575CA3255753FEAE1407A16F8C7A530662F98. play-t31/Intro EN.cmd launches CITY prologue. Telhados.cmd still enters the rooftop route directly.
- py -3 tools/test_story_subtitles.py with the usual --core --system --cue --artifacts --output options, repeat with --rescue. finalsub31b0 passed 62 cues, finalsub31b1 passed 19. Compared rendered pixels against the captions and checked Start skip to city (skip31b frame 3410). Next test PAL and physical CD seek timing. T30b reverse exit subpixel check remains open.

## T32c - 2026-12-15 - Genesis street and STG1A meeting

- Branch checkpoint/2026-12-01-frames at 465cea8. Local T30b and T31b changes retained. No changes to dist or existing save files. New builds, logs and launchers under build/stg1a-rooftops-20261212.
- The title intro previously continued through all of CITY, bypassing STG1A's choreography, dialogue and rooftop code. city.c now sets CITY_MEETING_MARKER in command word 4 at street X 744. stage1a_state.c consumes that marker once and enters room 1 at (32,208). Old CITY saves beyond the street still follow the old route. Use a fresh start for this path.
- T32 exposed overlap at the third line. stage1a_dialogue.h now sizes the meeting window to four or six rows, keeps the fall window at six and cues Cham on the first page. T32b had no actors in the first frame after changing modules. T32c queues Yuko and Cham before the first VBlank.
- US NTSC t32c-build/valis3.iso SHA256 FF87702858749E82C28A20739C73244F5BD308BEE3A9B7AFC3FA561B8A9B621B. play-t32/Fase 1.cmd starts at the street, Intro EN.cmd includes the videos. Telhados.cmd and Chefe.cmd keep their direct shortcuts. Interactive session confirmed CITY with audio.
- Genesis Plus GX, py -3 tools/test_stg1a_city_handoff.py with --core --system --cue --artifacts --output. Record --direct into cut32cref, then pass --reference cut32cref/timeline.json for cut32cmatch0 and repeat with --skip-intro for cut32cmatch1. Both routes matched all 2663 playfield frames (rows 96..223, excluding clock and text) and script counters. All six pages passed both border checks and the rooftop map loaded. A separate T30b direct capture (old30b_measure, excluding its old lower border check) also matched all 2663 frames. The roof load check uses boss initialization since walking without jumping does not reach the second beetle.
- sub32c0 and sub32c1 verified 62 intro and 19 rescue captions. motion32c, poses32c, magic32c and full32c passed, including all pickups, boss, six transitions and BRAM CRC. The subtitled rescue shifted the coast by 44 frames. Earlier floor probes missed the respawn or sampled an invisible blink. tools/test_stage_floor_alignment.py now samples every four frames over a wider interval. floorcheckt30b and floorcheckt32c both passed at boot line 176 on respawn (8953 and 8997). Check PAL scene timing and old CITY saves separately.

## T33e - 2026-12-15 - Street, abduction and automatic leap

- checkpoint/2026-12-01-frames at 465cea8. Retained T30b to T32c edits and all local saves and dist files. Added stage1a_text.h, updated CITY, STG1A, HUD and voice packers, resources, audio commands and integration tests. The local PCM attribute prevents Git from treating the bank as text.
- Checked [the user's longplay](https://www.youtube.com/watch?v=1zJoRvwnnX0&t=430s) in the browser from 7:09 to 8:27. Approximate anchors are the street line at 7:10, meeting at 7:22.7, five pages before the entrance, capture at 7:40.5, plea around 7:49, sword line at 7:52, leap at 7:54 and transformation line around 8:08. Kept Cham and Glames as in the opening subtitles. Page duration follows this particular playthrough. A/C advance and Start skips dialogue. Up at entry retains the old quick route.
- Original Japanese boss1/capture.mov and sound21b/ram.raw frames 659..786 give X 32..188, takeoff X 113, initial Y 208, apex 145. Use the scripted arc even with no controller input. H32 for the meeting/fall, H40 again for the rooftops. The last box holds the actor replay at tick 705 while Yuko reaches the sword. Street text appears on fresh CITY starts. Direct STG1A is still a shortcut.
- The isolated native sound21b mix is silent during the abduction with CD-DA muted. The scream appears as text. The audible gasp is an adaptation from Japanese track 19 at 52.36..52.94, not a verified separate scream recording. Regenerate with py -3 tools/pack_cham_voice.py <a19.wav> game/res/audio/city_cham.pcm. The first 32000 bytes keep the legacy CITY clip at 8820 Hz. The reaction plays at 11025 Hz. Regenerate the 33-pattern stage1a_room1_window.bin using pack_room1_window() in tools/pack_stg1a_room2_native_timed.py.
- T33 exhausted the CITY stack on load. T33b moved glyph indices to static storage. T33c fixed the late palette and clipped the captor above the HUD. The full-frame test caught the sword through letters at tick 223 in T33d. T33e made the affected HUD tile backgrounds opaque. The floor probe formerly sampled a single black seam after a two-pixel camera shift. It now checks two complete four-pixel roof repeats on both builds.
- build/stg1a-rooftops-20261212/t33e-build/valis3.iso US NTSC SHA256 ADFB824241C4D15A2C515A3E450D53FAF344137C080C7E6F9663A44E767D0951. Use play-t33/Fase 1.cmd for the street or Encontro com Cham.cmd for the scene. Preview Encontro-Cham-T33e.mp4 captured on GX with sound, 4758 frames at 59.923 Hz.
- Run tools/test_stg1a_city_handoff.py as for T32c. finalcut33eref, finalcut33ematch0 and finalcut33ematch1 passed. The controller is released before the first meeting line. All 3457 visible playfield frames agree across routes. The 11 meeting and fall page starts were within 0.5 s of the video samples. First street page visible 151 frames. PCM offset under three frames. voices33e, motion33e, poses33e, magic33e, full33e, recheck33t33e, recheck33t32c, sub33e0 and sub33e1 passed. Next verify PAL page holds, H32/H40 switching and the leap with real-time video. Check pre-existing CITY saves beyond the street separately.

## T34c - 2026-12-15 - Cham's capture cry

- Branch `checkpoint/2026-12-01-frames` at `7b4520e`. Local edits cover the Cham PCM and packer, voice playback, dialogue timing and two voice tests. The previous dist manifest change, untracked BIOS, ROM, saves and existing build directories were left alone. Work below lives in `build/stg1a-rooftops-20261212`.
- Listened to [the reference at 7:35 to 7:44](https://www.youtube.com/watch?v=1zJoRvwnnX0&t=455s). The high accent during the held pose also repeats in the music on Japanese track 38. The Japanese sound21b capture with CD-DA disabled has no independent cry there. T33e used a breath from track 19. T34 adapts an isolated call on Japanese track 68 using pitch-synchronous overlap-add to make a sustained 1.06 s voice cue. No audio from YouTube was used in the build.
- Rebuild with `py -3 tools/pack_cham_voice.py <path-to-a19.wav> game/res/audio/city_cham.pcm` with a68.wav alongside it. An optional third argument selects track 68 explicitly. PCM SHA256 `17045564A806C115F4E751B4EBBAE80C8C751CD33A07527E97D9E08D4F1A2A36`. The first 32000 bytes match T33e. The second clip uses 7350 Hz with FDN 462. T34 was loud against the music, so T34b set the cry's envelope to 0xa8. GX showed no clipped samples in the capture window.
- T34b US NTSC ISO SHA256 `6063A61E702683BE3EA57BBED596767466DA87D923412E0CA91F3C60A03C190E`. Listen to `Grito-Cham-T34b.mp4` (480 GX frames with audio) or start `play-t34/Grito da Cham.cmd`. The T34b PAL link failed with missing __divsi3 in dialogue_box and story_fade. T34c replaced those two PAL conversions with an exact reciprocal multiply checked for all 65536 unsigned inputs. T34c US ISO SHA256 `0FE7D1F4BB5F74C8404F3536DB881C4BED6328A781B85C09D7CF4E2DDEB341DC`, identical US disc module files to T34b. T34c PAL ISO SHA256 `FECFA7FD7554CD86191BAB1F9F30DF8201BBBDC686566337BEEE3E08F695FE8C`.
- GX tests passed. Run `tools/test_stg1a_city_handoff.py` as for T33e. The three runs finalcut34bref, finalcut34bmatch0 and finalcut34bmatch1 matched 3457 frames. check34c also matched the previous finalcut33eref timeline. The complete cry and tail correlate with the mix, starting 25 frames after the box opens. `tools/test_city_voice.py` passed in voices34b. For early advance, the direct route in `tools/test_megacd_libretro.py` with one extra event at frame 4102 (y or a for 3 frames) played the cue at +10 frames. Start at the same time suppressed it. Local `capture_pal34.py` direct PAL probe reached the roof and measured +21 frames (49.701 Hz) with a 115-frame capture box.
- Next check PAL from the street through the cut with the full intro, then check old CITY saves beyond the street. Keep the 32,000-byte legacy voice region intact.

## T34c follow-up - 2026-12-16 - Voice search

- checkpoint/2026-12-01-frames at 7b4520e. Preserved local T34c edits and existing dist changes. Scanned 54 Japanese CD audio tracks for sustained high harmonics and auditioned selected candidates. No confirmed separate Cham abduction cry. A heuristic scan for consecutive sectors with balanced ADPCM step changes found no convincing voice sample. This cannot exclude short or packed clips.
- sound21b has CD-DA volume 0 and ADPCM volume 100. The first nonzero stereo output at 48 kHz is at 37.36 s, after the grab. Compare the two repeating musical accents in build/stg1a-rooftops-20261212/Faixa-38-comparacao.wav (track 38, seconds 24 through 41). Kept the PCM unchanged. Next compare the US release with CD audio muted if a source becomes available.

## T34c follow-up - 2026-12-16 - US source
- Branch checkpoint/2026-12-01-frames at 7b4520e. Preserved the pending T34c edits and dist change. Local media found under H:/projetos and H:/Valis_3_(NTSC-J)_[TJCD0009] was Japanese. No US audio source located. Libretro Redump metadata identifies the US disc as TGXCD1024 with track 02 SHA1 CE47A755D8919847B97D1F4D71DEC19A839FC1BF. The longplay alone cannot establish that a separate voice exists. Keep the reconstructed PCM pending a user-supplied US capture or disc. Next compare the grab with music enabled and muted in the US version.

## T35b - 2026-12-16 - Rooftop polish

- checkpoint/2026-12-01-frames at 7b4520e. Preserved the T34c voice work and existing dist changes. Updated STG1A beetle, roof, magic, state, roof palette, packer and magic test. All runs under build/stg1a-rooftops-20261212.
- T35 applied a 31-tick impulse to every contact. The motion and magic routes then missed the gap and arena. T35b keeps the first beetle impulse and uses visual offsets for other rolls, peaking at 14 px horizontally and 10 px vertically. Kept guard shot timing and added anticipation before the second and following plumes. Changed wing transitions, skyline flash colors and shared sprite ramps. No extra tiles.
- Star slots 0,2,3,6,7 choose small MP, large MP or heal on opening using time, position and the open mask independently of the boss seed. Five of eight roll values select small MP, two large MP and one heal. All other rewards remain fixed. This distribution is a tuning choice. The updated test checks stable item identity through physical collection.
- US NTSC t35b-build ISO SHA256 29336BBDAEDEFD1A6FC154C79C16403C778BEF60CFC87E2BED350C287E085F1C. PAL t35bpal-build A554367493E51CA75BACAF9EF0A1C2E47E4168343783D9482A717C4658E79883. Genesis Plus GX passed tools/test_stg1a_roof_motion.py, test_stg1a_roof_poses.py, test_stg1a_magic.py and test_stg1a_ranges.py --actor 0 --reverse ntsc and pal. Four pickup timings including local variants alt1, alt3 and alt7 gave three reward sequences. All 12 items, both upgrades and 20 flame hits passed. Verified play-t35/Telhados.cmd entry via dummy SDL. Telhados-t35b.mp4 shows 602 frames with sound.
- Next inspect Cham and Valna contrast on the shared palette and near-wall damage while facing both ways. Keep the T35b movement trace as the baseline.

## T36c - 2026-12-16 - Party contrast and wall recoil

- checkpoint/2026-12-01-frames at 7b4520e. Preserved the T34c and T35b working tree and prior dist change. Updated tools/pack_stg1a_party.py, game/res/gfx/party.bin and game/src/stage1a_state.c. Rebuild only body sprites with py -3 tools/pack_stg1a_party.py --poses-only. The portrait tail and external audio are preserved. T36b missed the whip trailing to the left. T36c maps those pieces too. The shared CRAM remains unchanged.
- Yuko keeps her impact facing through the hurt frames. Signed visual recoil is bounded by sprite width, camera, arena, signs and actual roof height transitions. The movement and collision anchors are unchanged. Local walls36.c compiled from the active roll_center and floor functions passed all 29 offsets across every roof and arena X position. Local wall36.py forced guard contact at the left edge facing each direction in GX. Reviewed both captures at frame 4320.
- build/stg1a-rooftops-20261212/t36c-build/valis3.iso US NTSC SHA256 07DE3F8DD8DA1A2D4AE7B9BE8B373DA000B657DC20620772D450205E157E8B36. GX captures t36c-hero1 and t36c-hero2 at 4570, 4708 and 4790. Both tools/test_stg1a_ranges.py --guard --actor 1 and --actor 2 passed, as did roof_motion, roof_poses and magic. Use play-t36/Telhados.cmd, Cham.cmd and Valna.cmd. Next check the PAL variant and inspect recoil against sign edges with moving enemies on hardware if available.

## T36c PAL - 2026-12-16 - Rooftop validation

- checkpoint/2026-12-01-frames at 7b4520e with prior local edits preserved. Local EU PAL t36cpal-build/valis3.iso SHA256 C944F51D19385A7818CF0916C53B8987FBBA5B071795B15BCAEE717FB150764F in build/stg1a-rooftops-20261212. GX measured 49.701 Hz at 320x240.
- wall36pal.py left and right passed with injected contact at frame 4300. guard36pal.py --guard --actor 0, 1 and 2 passed low and aerial hit tests. Local play-t36-pal/Telhados.cmd starts at frame 3960 with a separate PAL pointer and saves. Next check recoil at the two signs against mobile enemies.

## T37 - 2026-12-16 - Stage 1 palette audit and Yuko damage

- checkpoint/2026-12-01-frames at 7b4520e. Preserved uncommitted T34 to T36 and dist changes. Edited stage1a_state.c and added tools/test_stg1a_colors.py. Native pce-hurt-trace-r2.json in build/stg1a-area4-full-20261205/ntsc-audit at updates 318..363 shows a left-facing source and constant foot height. Removed the artificial lift, compensated only the baked flip on dedicated hurt patterns and used the correct facing on the shared slide and recovery tiles. Kept collision positions and the wall bounds. Wall contact probes wall37.py and wall37pal.py passed in both directions.
- build/stg1a-rooftops-20261212/t37-build US SHA256 4C7776C3ACCD178E333E0547C1B0ABA09DFE23B361A89B14C095FDAEF2D13998, t37pal-build EU SHA256 FBAF9D157519417AA9B93299A0CCFB5ECD3B1E78A3BFAF2D3D0D441111B7D170. Local Comparar T37.cmd uses the new discs. Yuko-rolamento-PAL-NTSC.mp4 plays the first impact at quarter speed.
- GX test_stg1a_colors.py takes --core --system --cue --artifacts --output --route full, city, roof, spells or boss and --pal for EU. The initial direct route used the wrong menu frame and missed the first jump. Use 2325 for the direct selection and align PAL inputs to 3891. Supply MP and fire once in test RAM on the roof to exercise the three character spells. The measurement counts distinct RGB565 pixels including HUD each frame, excluding row padding. No hardware measurements.
- final37-full-us recorded 2920..11066 inclusive and final37-full-pal 2920..10015 without gaps from street through rescue. All five runs per region in Cores-fase-1-T37.csv total 27366 NTSC and 24815 PAL frames with no excess. Peaks NTSC/PAL street 31/31, meeting 46/46 on full runs, fall 49/51, roof 36/34, boss 44/44 and rescue 44/45. Additional boss runs covered both alternate spells. Next check damage while casting and under the two signs, keeping the complete PAL and NTSC color audits as regression tests.

### T38c - first boss dialogue and combat cues
checkpoint/2026-12-01-frames at 7b4520e plus local changes. Isolated under build/stg1a-rooftops-20261212, dist unchanged.
t38c 5B8E6CAC032FF4CE2A4430CE6A01C3C637DCBFFA7A8913403A02982EA804184A
t38cpal CBFF166FC573CA1AEA2AA68DA3AF28333CB3341AC37B2177F448FC173FC38325
Stage1a window row 6 uses 1205..1244 from unused action IDs 21..24. Four English cues for Japanese track 39, Start clears window, Up bypass loops music. T38 failed link on signed modulo, T38b PAL froze before sprite upload. T38c waits for upload and age 13. GX c38false.py and c38true.py checked dialogue, Boss-T38c.mp4. test_stg1a_colors.py --route full final38-full-us and final38-full-pal passed through rescue, boss peak 44 both. Original boss1 capture.mov has no audio stream. Bolt and defeat samples are provisional. Next record native boss throw and defeat with CDDA muted, compare PSG and replace as needed.

### T39 - native PSG, stage 1 boss
checkpoint/2026-12-01-frames 7b4520e plus previous dirty T34..38, dist untouched. Under build/stg1a-rooftops-20261212 US t39-build AA34A0BEADF081C7DAB6BB12C745B3BF19534592D7753A6C88A484E278F6DA94 and PAL t39pal-build BAFA9D85DC6E05616180D9A24E93F363C3B074BE3EEA7784B52F63F4F96A1CD9.
Mednafen valis-fire17, prepared HP/MP at 4810, sound21b settings, -soundrecord /capture/psg.wav -pce.cddavolume 0 (quote dotted option in PowerShell), PSG 100. descent2739 from descent27 input 6000 frames. orb39 from boss1 5600 frames, both pad polls right 4810..4979 then neutral. SAT 472 travels silently, RAM 38d drops 21 to 19 at 5046 with PSG onset. Death 5511, nine pulses. Run py -3 tools/pack_stg1a_boss_sfx.py build/stg1a-rooftops-20261212/orb39/psg.wav build/stg1a-rooftops-20261212/descent2739/psg.wav. Makefile appends 8192 bytes to party for SPX banks 13..14. shared.h, spx.c, stage1a_roof.h, stage1a_state.c. GX test39.py (colors with audio enabled) full passed both regions. Waveform correlation found orb hits US 9007/9217 PAL 8165/8340 and nine bursts each. Standalone orbtest39 had out-of-range captures, superseded by these full runs. Boss-T39.mp4 via movie39.py. PAL rescue still uses one tick per display frame. Next review PAL rescue duration against PCE before changing the whole sequence.

### T40 - PAL rescue timing
checkpoint/2026-12-01-frames 2c9114f with local stage1a_state.c and test_stg1a_colors.py edits. Existing dist manifest unchanged. Under build/stg1a-rooftops-20261212 t40pal-build 3EA4DA7D047580A016882DE2E9844EDBE59A5680A1CF2258B187A4097BB4C7D2 and t40-build 7885151B2A0634AA0A5788722BD0E9CD89A0490CA51036DF45B3D34E95152AF2. GX test39.py --route full logged final40pal and final40. Visible rescue excluding blank load 648 PAL frames (13.038s, previously 15.674s) and 779 NTSC (13.000s). Correlated all nine explosion samples, last onset 4.849 vs 4.840s from first. Zero color violations. Added 80ms duration tolerance to full route. Next compare the falling and landing poses with descent27.

### T41c - rescue poses, rooftop enemies and signs
checkpoint/2026-12-01-frames 2c9114f with T40 edits and stage1a_state.c, stage1a_beetle.h, stage1a_roof.h, pack_stg1a_rooftops.py and stage1a_roof_motion.bin. Existing dist manifest unchanged. build/stg1a-rooftops-20261212 t41c-build US 3F05FB514D0C1A1827528D36D6E26FBD520B15CDBA638DBCC1A2D325C45493B2, t41cpal-build C5AEEBB7F9FE1CD2A381ED35BA1E8C9CD4AD7210F7B2D37867A9E62BF9C91605.
descent27 SAT 5805..6161, clipped fall, walk from 6094, kneel 6161. T41 failed link __modsi3, T41b uses a walk counter. T41c splits idle/stride guard patterns per boss1 2407..2545, beetle air 2211..2252. checks41/check41.py generated native C tests, gcc check.c with frames.txt passed 3475 updates and floor.c passed 2048 drops and four sign walls. GX final41c and final41cpal full routes zero excess colors. motion41c and poses41c passed US. movie41.py generated Resgate-T41.mp4. Next verify enemy contact extents and attack boxes separately against native damage events.

### T42b - Stage 1 contact and attack boxes
checkpoint/2026-12-01-frames 2c9114f plus local T40/T41c and stage1a_combat.h, stage1a_party.h, stage1a_magic.h, stage1a_roof.h, tools/test_stg1a_hitboxes.py. Dist manifest left alone. Isolated build/stg1a-rooftops-20261212.
t42b 470AF4B370EB6056DBEBEECDFB55DD53BBD3E6F364ACD57D589C54067117F12E
t42bpal 255C8EBF14ADCEAD7F24C819E20EF6FE9BBBE9A6FF3B27B8D5D8A7D8F8EE8833
Native boss1 and orb39 live.bin, low270/272, STG1A mc1 code C23C C396 C446 C53F. Body radius 3 by 22/14/8 with centres 24/16/8 above feet. Beetle and guard contact and target coincide. Boss body 16x28 at -36, attack target 10x24 at -40. Flame 12x4 and orb 6x6. Keep native weapon radii 2x22, 28x20, 4x6. T42b restores half-pixel beetle positions and 30/16 orb motion, +8 collision anchor below centre. GX final42b and final42bpal full routes through rescue passed. US party, powered party, roof_motion, roof_poses and magic tests passed. python3 tools/test_stg1a_hitboxes.py with host cc in valis-fire17 passed 53253 cases (includes 54 attack spawns). Next compare damage windows with full Cham and Valna boss runs, especially recovery and overlapping shots.

### T43 - single character boss runs and palette workflow
checkpoint/2026-12-01-frames 2c9114f plus prior T40..42b changes, local stage1a_roof.h, stage1a_state.c, test_stg1a_hitboxes.py, test_stg1a_colors.py, test_stg1a_solo.py, .agents/skills/genesis-61-colors. Existing dist untouched. build/stg1a-rooftops-20261212 US t43-build B866AD3D700E9DC7A5F5A56D7F4D7867A5744E0BD01FA55BDD2E2CFF3ED02793 PAL t43pal-build B7B0742E6027437D5C3D978154AD9AA267D9EECDE7F7F29644CCD97BC934B907.
Reference ig4Rs-nOp78 11m27..11m47 shows Yuko. Native boss1 frame 5120 slot16 timer 10, C7DD and C5E6, low271, air241, v24p0..2. Craft ev_5dce0bcd4196643d48a8194a3b9be3df62e6750e574a0ebea4a66378b364dfc2 confirms US damage.12. Keep flash separate and consume whip once. Lock aerial release through landing. Initial static runs missed teleports. test_stg1a_solo.py --actor cham then valna with standard US GX parameters, outputs chamsolo43 and valnasolo43. Control only, 26 and 40 hits, 80 HP. Cham-T43.mp4 and Valna-T43.mp4 peaks 45 and 47. Full GX both regions through rescue, 53277 host cases. extract43.py native SAT sheets, assets43/genesis, validate skill with quick_validate.py. Next measure native solo fights for direct end-to-end comparison and add PAL solo scripts.

## T46 — costa no Genesis Plus GX

Base local `checkpoint/2026-12-01-frames`, HEAD `2c9114f`. Arte recompilada a partir dos estados locais, com 165 tiles e mapa do mar de 1.472 bytes. As quatro paletas oferecem 54 cores distintas incluindo o fundo. A geração repetida reproduziu os oito arquivos.

- [x] T44 revelou uma faixa preta na segunda metade do mar. T45 corrigiu a cópia, mas a troca de tela ainda cortava o fundo em NTSC. T46 envia câmera e sprites antes do mapa.
- [x] `tools/test_stg2a_layers.py` mediu 450 quadros por região entre câmera 0 e 768, pico de 52 cores em ambas. A faixa de rochas acompanhou a meia velocidade programada dentro da tolerância do teste. Evidências em `build/stg1a-rooftops-20261212/layers445` e `layers44pal5`.
- [x] `tools/test_stage_floor_alignment.py` passou em NTSC nos telhados, transição, rampas e retorno após perder uma vida. O teste reconhece a sola escura e verifica o sprite um quadro após a mudança das vidas na RAM. No quadro 8870 os pés estavam em y=176. Registro em `floor46b.log` na mesma pasta de testes.
- [ ] Próximo trecho em 13min16 do vídeo ig4Rs-nOp78. Implementar o encontro com o soldado, revisar sprites e medir a paralaxe contra a referência antes de ajustar o primeiro vão. Validar também a transição completa em PAL.

## T49 — encontro do soldado

Base checkpoint/2026-12-01-frames em 2c9114f. A T49 substitui a meia velocidade uniforme da T46. O vídeo [13min02 a 13min28](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=782s) orientou a pose, o enquadramento, a ordem das notícias e a paralaxe. O sprite é um desenho novo com três poses e as quatro páginas em inglês são adaptações. A aproximação é jogável. Em x=120 no chão começa a conversa de 22 segundos. A/B/C avançam e Start pula.

- [x] Teste de camadas no Genesis Plus GX em NTSC e PAL com 1.764 e 1.544 quadros. Pico de 48 cores durante a conversa e 52 no trecho completo. Resultados em build/stg1a-rooftops-20261212/meeting491 e meeting49pal1. Os 223 tiles do encontro ocupam 645–867 abaixo dos itens em 960.
- [x] Rota NTSC desde os telhados e reaparecimento em floor49.log. O teste antigo capturava a tela preta de carga. Primeira amostra deslocada para 8640. Em resume49 o jogo salvou e retomou em x=52, abriu quatro páginas distintas e voltou ao controle até x=220.
- [ ] A velocidade distante de 1/4 e a próxima de 1/1 são estimativas visuais. Refinar o horizonte montanhoso e o vão de entrada. A parede atrás do diálogo é cenográfica e o controle de continuação usa a posição, sem persistir uma marca de conversa concluída.

## T53 — primeiro vão e horizonte

Base local checkpoint/2026-12-01-frames em 43d60b4. Referência visual nos [saltos da costa](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=780s) e [na subida](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=817s). A escala ainda é estimada. Em x=192–223 não há apoio. A plataforma x=224–383 recebe os pés em y=144, 32 px acima da saída. A abertura fica livre das patrulhas provisórias. O item em x=280 subiu com a plataforma.

Os padrões locais de VRAM $100–$147 formam uma faixa repetida de 64 px. A montanha avança a 1/4 da câmera com revelação vertical de 40 px. A água próxima acompanha a câmera. Na T50 o plano B ficou preto, na T51 o fundo vazava pelo painel e na T52 a faixa de rolagem cortava uma ilha. A T53 usa DMA, fundo opaco no painel e uma linha de blocos livres para a mudança de velocidade. O teste usa a posição da câmera no quadro capturado.

Genesis Plus GX em build/stg1a-rooftops-20261212. stg2a_layers53-3 e stg2a_layers53pal-3 verificaram 1.764 e 1.544 quadros com pico de 51 cores no quadro 2450 em ambos. Foram 53 cores distintas disponíveis. Os testes jump53 e jump53pal confirmaram queda e perda de uma vida no salto curto, pouso em y=144 no longo. Os 219 blocos do cenário, 480 dos personagens e 223 do encontro terminam no índice 921 antes dos itens em 960.

Próximo passo sugerido — calibrar os trechos depois da primeira plataforma e os inimigos da subida. A geometria posterior continua provisória. Sem validação em hardware real.

## T56 — plataformas e combate da subida

Base checkpoint/2026-12-01-frames em 43d60b4. [Referência de 13min35 a 13min44](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=815s). A geometria foi estimada a partir das bordas da imagem. Os novos vãos começam em x=432, 656 e 880, com largura de 48 px. Os pousos seguintes ficam em y=128, 160 e 144. A câmera acompanha o salto para manter os pés e a cabeça abaixo do painel. A saída exige chegar ao fim em solo firme e permite deixar os dois inimigos para trás.

O estado local mc0 fornece os sete quadros do escorpião em CDRAM $ae87 a $af0a e as duas poses aéreas nos padrões 256 e 260. O inimigo aéreo usa uma adaptação da paleta roxa. As duas silhuetas brancas usam os mesmos contornos. O vídeo mostra Cham interrompendo os adversários. Alcance, dano, mergulho, cadência e conteúdo das estrelas são aproximações. Verificar com uma gravação do PC Engine sem contra-ataques.

T54 travou na saída da conversa por um acesso desalinhado na lista de sprites. T55 corrigiu a gravação em palavras de 16 bits. T56 corrigiu a posição da câmera e a estocada. A VRAM usa 0–152 para o cenário, 153–584 para a protagonista, 585–632 e 1024–1439 para inimigos, 633–855 para o encontro e itens a partir de 960.

Em build/stg1a-rooftops-20261212, stg2a_layers56-3 e stg2a_layers56pal-3 passaram nos quatro pousos, sete poses, mergulho, retorno e testes de dano. Pico de 54 cores em 1.789 quadros NTSC e 1.569 PAL, nos quadros 3984 e 3764. O teste stage_floor_alignment56-2 passou desde os telhados até o retorno após queda em NTSC. Próxima revisão — conferir a passagem para STG2A2 e a cadência com outra captura. Sem teste em console físico.

## T58 — cachoeira vertical

Base checkpoint/2026-12-01-frames, 4a8258e. A [referência](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=911s) mostra uma transição escura e plataformas em zigue-zague. A rota do port foi condensada. O estado mc1 fornece a água e as pedras, o mc0 fornece os quadros da planta e do escorpião. O voador verde foi redesenhado. O mapa e as temporizações são estimativas. O plano A acompanha a altura e o B usa metade do deslocamento com corrente contínua. A saída no alto leva à floresta.

Genesis Plus GX em build/stg1a-rooftops-20261212/waterfall58-3 e waterfall58pal-3. Na primeira rota faltou vida ao enfrentar o escorpião. O teste final coleta recuperação e registra oito alturas de pouso, da costa até a saída. Pico de 54 cores na cachoeira e 55 disponíveis. Seis testes de paleta passaram. Continuar a revisão das cenas seguintes e do vídeo da história. Sem teste físico.

## T69 movie presentation

The old streams reused live tiles on 120 updates. Genesis Plus GX NTSC
showed 330 distinct changes in the opening which matched no decoded
image on the corresponding track. The packer now protects the visible
slots, and the player stages the map and palette in main RAM for VBlank.
PAL V28 can report line $E0 twice, so the player also waits for active
video before allowing another presentation.

Run `tools/verify_story_stream.py game/res/gfx` with NumPy and python-lz4.
Its optional `--output` mode transcodes a separate copy and compares the
decoded ticks, palettes, lines and tile contents. All 1050 update records
survived transcoding. The track 09 stream was already safe and unchanged.

T69 PAL and NTSC passed `tools/test_story_frames.py` and
`tools/test_story_subtitles.py` both normally and with `--rescue`.
The image test compares the top 192 lines against the decoded RGB565
images for each track and counts colors across all 224 lines. All 386
distinct opening images and 96 rescue images appeared with no unmatched
changes during playback. Peak counts were 24 and 22 respectively.
The subtitle test samples the central portion of all 81 cues. These are
image and cue coverage checks, not a frame-accurate audio sync measurement.

### T224 fire and street jump
Local US NTSC incremental build from valis-t223 under build/stg1a-rooftops-20261212/t224-fire. GX roof route reached rescue with 4 HP steps and no color violations. Jump vs idle with B at 3340 showed feet 136 vs 192 at 3355 and identical 3400-frame audio. Next check PAL and visually review boss teleport tracking and street pacing. No dist replacement.

### T225 fire tracking
Restored the per-sword nine-block threshold from the 878 steering checks against boss17/live.bin. Refresh fire tiles on release. US NTSC build/stg1a-rooftops-20261212/t225-fire/samples and left (test-only RNG seed at 6064) reached rescue, peak arena 44 colors. Left reappearance x=1808, HP 48 to 44 to 40. YouTube inaccessible. No digit substitution reproduced. Next verify PAL and review a capture of the reported digits.

### T227c coast and waterfall
Local builds under build/stg1a-rooftops-20261212/t227c-{ntsc,pal}. Genesis Plus GX tools/test_waterfall.py --source --plants --storm passed in both regions with 24 landing heights, 56 colors peak and 4 HP at the exit. Earlier fade blocked the first jump, then missed the initial plant pose. T227c presents the spawn first and accepts input as the palette brightens. Ramp interpolation, water speed compensation, HUD priority and scorpion strike alignment changed. YouTube unavailable. Next compare camera and transition timing against the original video at 15m11s.

### T230 — costa e cachoeira da fase 2

Base Git 88ebda2. Inclui os ajustes da T227c, interpolação das rampas da costa, contorno opaco das rochas e a troca do desenho provisório pelo soldado do estado mc0. A composição usa os padrões 584 e 558 da SAT do PC Engine. O encontro acontece após o primeiro vão. Os registros 4 e 5 do mapa orientam os dois soldados. O segundo fica na rota inferior, com os pés em (2560, 320).

Genesis Plus GX, tools/test_waterfall.py --plants --storm, com --pal na versão europeia. As duas rotas chegaram à floresta com 4 HP, 24 alturas de pouso e pico de 56 cores. A inspeção visual do segundo soldado usou posicionamento direto em memória, sem alterar a ISO. A rota normal até ele ainda precisa de validação.

Artefatos locais em build/stg1a-rooftops-20261212, com test.log e test/route.csv em cada pasta. SHA-256 das imagens testadas:

- t230-pal/valis3.iso — 68C329DEDEA0D01BDE796AE2247EA73F954C711C1665B2D05E98B23CF6A993E8
- t230-ntsc/valis3.iso — 1A8BD556638DC0EA3D40691EA26E22E9A2EBB86BCDB02684F1F2513270B10495

#### Próximos passos

1. Chegar ao segundo soldado pela rota inferior só com comandos do controle em PAL e NTSC. Conferir acesso, colisão, câmera, retorno e restauração das cores dos inimigos ao sair da tela.
2. Conferir no original se há interação com o segundo soldado. Revisar o primeiro diálogo, o enquadramento e os contornos das plataformas ao avançar e voltar.
3. Comparar a passagem para a cachoeira por volta de 15min11s do vídeo ig4Rs-nOp78. Medir a corrente, a rolagem do fundo e os ataques durante a subida. Repetir a rota com --source --plants --storm e conferir o limite de 61 cores nas duas regiões antes de seguir para a floresta.
4. Ao regenerar coast_full.bin e coast_meeting.bin, recompilar stage2_state_res.s para evitar reutilizar gráficos antigos. Manter as imagens de teste separadas de dist.

### T231c — segundo soldado e cura na rota inferior

Base 0258dc0. O segundo soldado tem duas páginas de diálogo, adaptadas para inglês a partir da conversa no PC Engine. A referência usou um estado preparado para alcançar o trecho. As sondagens da física original corrigiram os apoios em Y=384 e Y=432 sob o soldado. Na T230 era possível cair pelo chão depois da coleta.

No Genesis Plus GX, tools/test_waterfall.py --soldier percorreu a costa só com comandos do controle em PAL e NTSC. O teste conferiu as duas páginas, a abertura da estrela 68, a coleta separada do ataque, a recuperação de 16 para 20 HP e o retorno a Y=320. A rota separada com --source --plants --storm chegou à floresta com 24 alturas de pouso. Pico de 56 cores em ambas as regiões. Os oito testes de tools/test_stage_palette.py passaram.

Evidências locais em build/stg1a-rooftops-20261212/t231c-{pal,ntsc}, incluindo lower/soldier.csv, lower/soldier-20.png, lower/soldier-50.png, lower.log e full.log. SHA-256 das imagens locais:

- PAL EF95B868AC9E94A6D776CDED71239388B73DA3AB1D807A6509D5C849B6F70D17
- NTSC D60A9069BBD0D280927B2487D696AEB2223959F95C19EB0FD07A689A86B1EF05

#### Próximos passos

1. Testar individualmente os demais power-ups da fase 2. Começar pela estrela 87 de aumento de poder e conferir espada, dano e HUD antes e depois da coleta. Cobrir MP, magia, vida extra e recuperação em seguida.
2. Comparar com o PC Engine o comportamento das estrelas e do segundo diálogo ao voltar, morrer e carregar um salvamento. Testar a saída da rota inferior até a cachoeira em uma única partida.
3. Rever colisões de inimigos e projéteis nas bordas das plataformas. Conferir o retorno das cores dos inimigos ao sair da área do soldado e a paralaxe na entrada da cachoeira.
4. Repetir --soldier e --source --plants --storm em NTSC e PAL após as alterações. Manter o limite de 61 cores e recompilar stage2_state_res.s sempre que os arquivos gráficos da costa mudarem.

### T232b — Stage 2 power checks

Genesis Plus GX US/NTSC and EU/PAL passed test_waterfall.py --source --plants --storm and test_stage2_powerups.py. Peak 56 colors in these runs. Coast and falls now update the sword, MP and HP independently. PCE star 87 moved the tip from column 15 to 18. The port uses 15/18/21, with normal/full damage 2/3, 3/4, 4/6 from the existing Yuko table. Reach increments of 16 pixels are estimates.

The controlled test prepares ten drops and enemy positions in RAM, strikes star 87 at all three levels and measures HUD pixels. Source tables matched for coast (17), falls (14), forest (29) and keep (31) via check_ascent_stars and check_zone_stars. Next verify individual pickups in normal play, measure reach and damage per enemy on PCE and review the later rooms separately.

### T233 — Ondas da espada na costa e na cachoeira

No Beetle PCE Fast, tools/check_stage2_sword_pce.py repetiu 12 casos com o estado local build/stg2a-audit-20261205/pow232/s0840.bin do STG2A japonês. O teste prepara o nível em BaseRAM $038C. Com Yuko em X=2685, a onda apareceu em 2703 e avançou 2 px por quadro. Os intervalos de 23, 24, 42 e 43 quadros deram, respectivamente, golpe bloqueado, normal, normal e carregado. Posição em $0DB5/$0DE8, contador em $0B84 e força em $0A52, com o slot anterior para sobreposição. O replay à esquerda em build/probe233c partiu de X=2821 e chegou a 2741 no nível 2 carregado.

| Nível | Força normal / cheia | Quadros normal / cheia | Alcance do centro em px |
|---|---|---|---|
| 1 | 2 / 3 | 8 / 24 | 32 / 64 |
| 2 | 3 / 4 | 16 / 32 | 48 / 80 |
| 3 | 4 / 6 | 24 / 40 | 64 / 96 |

O port admite duas ondas simultâneas. A onda abre estrelas a até 10 px no eixo X e 30 em Y, seguindo a geometria da fase 1. A referência star7/live.bin mostra a abertura em X=238 para a estrela em 248. PAL usa seis passos por cinco quadros, intervalo 20 e carga 36. O efeito visual reaproveita ITEM_SPARK. A colisão com inimigos ainda assume corpos de 16×16 e consome a onda no primeiro impacto. Falta medir por espécie a geometria e a perda efetiva de HP, além do intervalo com o item de velocidade.

Genesis Plus GX US/NTSC e EU/PAL passaram tools/test_stage2_powerups.py (RAM preparada, seis golpes, 24 limites de alcance e quatro intervalos), tools/test_waterfall.py --soldier e --source --plants --storm (rotas separadas por controle, 24 alturas na subida). Pico de 56 cores. Os oito testes de test_stage_palette.py passaram. Evidências em build/stg1a-rooftops-20261212/t233-{NTSC,PAL}, com CUE referenciando os WAVs de ../t223-build. Builds incrementais sobre valis-t223 e valis-t223pal, dist preservado.

- NTSC SHA-256 77488977A13ABD88E45A12805FFB6F16987CAC0EBB898DB4E5CF967B2113E77C
- PAL SHA-256 46176182F951B9325CF59479A0ACC2EE30988DA93B95C017C294A2F2EADB651B

### T234 — Onda original e colisões de STG2A

Referência japonesa TJCD0009, TRACK 02 MODE1/2352, INDEX 01 00:44:65, 2048 bytes a partir de +16. A inicialização usa os 40 setores a partir de 344 relativos à faixa. MPR 4/5/6 = $82/$85/$83. tools/test_stage2_boxes.py executa $56D2 para os registros válidos de 12 a 59 e lê $2618..$26C7 e $272B. Contato em $C2A7, alvo em $C446. Distâncias verticais abaixo indicam pixels acima dos pés do ator original.

| Tipo | Centro e raios de contato | Centro e raios do alvo | Dano por contato |
|---|---|---|---|
| 3 escorpião | 16, 16×14 | 20, 16×18 | 4 |
| 4 tempestade | 112, 14×16 | 112, 12×16 | 3 |
| 5 planta | 16, 14×14 | 16, 14×14 | 2 |
| 6 e 7 saltadores | 16, 12×12 | 16, 12×12 | 2 |

$C23C usa raios 3×22 em pé e 3×8 no deslize, que causa 3 de dano. $C728 e $C795 dão 90 e 10 quadros de proteção e reação em NTSC, adaptados para 75 e 8 em PAL. A geometria é aplicada em pixels inteiros. Ainda faltam as frações Q4 e uma medição separada da ferroada, do raio e das magias. As regras especiais de ferroada e raio continuam aproximadas.

Arte de build/probe233b/s0045.bin, Beetle PCE Fast após carregar pow232/s0840.bin e atacar no quadro 40. tools/pack_stage2_wave.py usa SAT 1 e 0, padrões 864 e 872, paleta 6. Doze tiles de 976 a 987, dois sprites de 16×32 e 16×16, linha 3 com os índices 13/12/11 para os seis tons originais. tools/test_stage2_wave_pixels.py conferiu os dois módulos e os 229 pixels opacos nos dois sentidos em cada região. As capturas em power/wave-{left,right}.png usam inimigos desativados para evitar oclusão.

- 432 limites na costa e 1008 na cachoeira comparados em C com o inicializador PCE. test_stage_combat.c e oito testes de paleta passaram.
- Genesis Plus GX US/NTSC e EU/PAL passaram test_stage2_powerups.py, test_waterfall.py --soldier e test_waterfall.py --source --plants --storm. Coleta e alcance usam RAM preparada. As duas rotas independentes por controle chegaram ao retorno do soldado e à floresta. No último quadro da subida, 1 HP NTSC e 5 HP PAL. A diferença de exposição ao dano ainda requer comparação com a rota original.
- Pico de 56 cores nos quadros 3063 do soldado e 3215 da rota completa. Amostragem da lista em $FFF900 a partir do quadro 2503 na rota completa, máximo de 19 sprites por quadro e 8 sprites / 176 pixels por linha nos quadros 3855 NTSC e 3854 PAL. Evidência em build/stg1a-rooftops-20261212/t234-{NTSC,PAL}/checksat.log.
- Builds incrementais locais, WAVs em ../t223-build, dist preservado. SHA-256 NTSC D838553BAD95BAD07A6D98DE172CBE0E0360CD73D74D5BAFC0DA24316CA70C45 e PAL DA890DBC317666DD672F5FEB2811E5A4B79EEE9B98D2481477F1D3435E67EA35.

### T235 — investigação em andamento, transferência de contexto

Checkout checkpoint/2026-12-01-frames HEAD 39172d9. Preservar T232b/T233/T234 no working tree, headers e testes não rastreados e dist. Sem escritores ativos. T235 só adicionou tools/report_stage2_damage.py e tools/check_stage2_hurt_pce.py. Nenhum bloqueio técnico.
- build/t235-before.txt gerado por tools/report_stage2_damage.py com os dois t234-*/full/route.csv --details. Primeira tentativa NTSC entrou com 22 HP e morreu no quadro 5778, PAL entrou com 24 e morreu no 5449. Segunda parte de 24, NTSC sofreu 10 golpes e terminou com 1, PAL sofreu 8 e terminou com 5. Teste --plants espera 355 quadros sob fogo. tools/test_waterfall.py usa n%16 global para apertar A em fases diferentes entre regiões. Inimigos avançam por quadro, proteção 90/75, espada 24/20. Investigar origem dos danos sem igualar HP artificialmente.
- pwsh -File build/native235.ps1 passou, 144 quadros de três replays Beetle PCE Fast, build/t235-pce/hurt.csv. $C728 dá vx oposto à direção ($26 bit 7), recuo 1px por 31 atualizações inclusive segurando direita. Ação $243C=10 por 30, poses $246E=25,23,22,8 por 6,6,6,12, proteção $24EB=90. Implementar recuo com terreno e bloqueio de controle em stage2_state.c e stage2a2_state.c. Medir ferroada e raios de coast_ascent.h e coast_storm.h via build/check234.py e build/dyn234.py. Arte local build/hurt235/s0015.bin e PNGs.
- Copiar build/t234.ps1 e build/check234.ps1 para t235.ps1 e check235.ps1 substituindo t234- por t235- e incluir todo novo arquivo alterado no foreach do Docker incremental. Rodar pwsh -File build/t235.ps1 NTSC e PAL separadamente, depois pwsh -File build/check235.ps1 power,soldier,full. build/boxes234.cmd para testes C. Registrar conclusão aqui.

### T235 — costa e cachoeira, implementação e validação

- tools/check_stage2_special_pce.py executou $584D com o bloco local STG2A 344. Na ferroada, pose 57 nos passos 19–28 de 36. Nos raios, poses 70/71/72 por dois passos cada nos últimos 60 de 240. Sem nova entidade em $2A27 e sem deslocamento ou ampliação da caixa de $C2A7 nesses ensaios. Removidos os retângulos extras de dano. A conclusão se limita aos handlers e estados medidos.
- A partir dos três replays de tools/check_stage2_hurt_pce.py, recuo de 31 passos de 1 px contra a direção da personagem, com terreno, bloqueio de comandos e proteção por 90 atualizações em ambas as regiões. Aproximação visual com a pose de queda disponível e piscadas. Permanecem pendentes as poses 25/23/22 e a comparação vertical quadro a quadro. O tempo real de 90 atualizações é maior em PAL. A espada mantém os intervalos regionais de T234.
- build/boxes234.cmd passou 432 + 1008 limites. Builds via build/rebuild235.ps1 NTSC e PAL. Em build/stg1a-rooftops-20261212/t235clean-{NTSC,PAL}/ passaram power, soldier e full de build/clean235.ps1 com T235VIDEO definido separadamente por processo. Genesis Plus GX, pico 56 cores, 25 impactos não fatais verificados por região, 568 amostras de sementes incluindo descarte fora da câmera. CUE e respectivas 55 referências presentes, WAVs em ../t223-build. dist preservado.
- tools/report_stage2_damage.py nos full/route.csv. A rota aguarda a salva das plantas. Primeira vida entra com 20/22 HP e morre em ambas. A segunda usa sequências de controle específicas de cada região, selecionadas em busca com savestates e reproduzidas desde o boot sem restauração nem escrita de HP. Dez golpes, 23 pontos de dano em cada uma. PAL coleta +4 no quadro 7566 (x119, pés 1496). Chegada à floresta com 1/5 HP. Esses resultados explicam a diferença desta reprodução, sem estabelecer equivalência de dificuldade para entradas idênticas ou para o T234.
- SHA-256 dos ISOs NTSC 57EEE3958F68F806A0D0E73ED9AF3B4D828FC4FFAF25B6337916D25822954C1A e PAL E52AC5C57B3E8E7E714929768E72F2B01ABCFCA1BDDF3CB61D65DB59098658C4.

### T236 — poses e queda durante o recuo em STG2A

- tools/pack_stage2_hurt.py extraiu TJCD0009, faixa 02 MODE1/2352, INDEX 01 00:44:65, payload de 2048 bytes. RomProvenance.STG2A_YUKO em 0xC000 para padrão 640. STG2A setor 344 + 36, banco $84, tabela $A4F6 e descritores $A79E, $A78D, $A787 e $A6A2. Conferidos os padrões na VRAM do mc0 e o banco na CDRAM. Sem redesenho. Paleta 3 já existente. Os 72 tiles de stage2_hurt.bin incluem a pose 8 específica do recuo.
- build/trace236.ps1 confirmou 144 atualizações Beetle PCE Fast. SAT em build/t236pce/f*.bin. build/vel236.ps1 variou $24A0 no mesmo estado para medir subida, ápice e queda. stage2_hurt.h mantém a velocidade recebida, avanço de meio pixel por atualização, salto do zero e teto de queda de 5 px. As colisões continuam no terreno do port. Poses 25/23/22/8 por 6/6/6/12, piscadas em pares e 31 passos horizontais. Mesma contagem de atualizações em PAL e NTSC, portanto duração real maior em PAL.
- Descartar t236-* inicial por conflito com SAT e HScroll. Versões finais em build/stg1a-rooftops-20261212/t236b-{NTSC,PAL}/valis3.cue, WAVs relativos em ../t223-build, dist preservado. VRAM 992–1015, 1456–1471 e 924–955 na costa ou 1400–1431 na cachoeira. Conferidas capturas das quatro poses na costa NTSC e cachoeira PAL.
- pwsh -File build/t236b.ps1 NTSC e PAL, depois pwsh -File build/run236b.ps1 NTSC full,power,soldier e equivalente PAL. Todos passaram em Genesis Plus GX. tools/check_stage2_recoil.py no diretório full comparou SAT e deslocamento livre em hurt.csv e route.csv. NTSC 21 impactos, 332 passos aéreos. PAL 24 impactos, 395 passos aéreos. Pico 56 cores em ambas. Roteiros de controle recalibrados após alteração da trajetória. Floresta na segunda vida com 9 HP NTSC e 3 PAL. Entradas distintas, sem inferência sobre dificuldade relativa.
- SHA-256 ISO NTSC 9288AEE32A2DD3A4EA5F5DDCD1D82536E42A1ABEA620191E86F2424B4BC981C6 e PAL 6C3D539908D7FF0C58CF3514E5EA4B75B9B93A9845E13F47E6DD889AE13A5142.

### T237 — início, transferência aos 60%

Sem escritores ativos. Mesmo working tree de T236, sem commits. T237 só criou tools/probe_stage2_landings.py e build/land237.txt. Rodar python tools/probe_stage2_landings.py. 160 quedas PCE restaurando RAM e MPR em probe_phase2.capture e probe_phase4_floor.drop, x da amostra vai de x-4 até x+11. Na cachoeira plataforma y1712 termina em x95 no grid mas ainda pousa em x100 e cai a partir de x101. Também y928 em x100 antes da rampa. Rampa y1952..1888 no PCE dá 1951-((x-96)>>1), 1px acima de floor_height. Rampa y960 e duas inclinações na costa coincidem no interior. Medir outras extremidades e recuo, implementar em game/src/stage2a2_state.c e coast_full.h, preservar colisões das sementes e inimigos onde necessário. T237 ainda sem implementação e sem builds.
- Copiar build/t236b.ps1 e build/run236b.ps1 para t237 e run237 substituindo t236b- por t237-. Rodar pwsh -File build/t237.ps1 NTSC e PAL separadamente. pwsh -File build/run237.ps1 NTSC full,power,soldier e PAL. python tools/check_stage2_recoil.py build/stg1a-rooftops-20261212/t237-NTSC/full e PAL. Os scripts de controle de tools/test_waterfall.py podem precisar recalibrar. Para buscar rotas de segunda vida via libretro veja build/search236.py, build/start236.py e build/searchfrag235.txt. Reproduzir sem editar RAM. Preservar dist e todos os locais. Registrar conclusão e links CUE.

### T237 — terreno da costa e cachoeira

- python tools/probe_stage2_landings.py, build/all237.txt. 464 quedas em STG2A local (344), RAM e MPR restaurados. Na cachoeira, margem de 4 px à esquerda e 5 à direita nas plataformas planas amostradas (544, 1440, 1712, 2336). Generalizada para os planos da grade, exceto a união da subida. Em x96..223 a subida usa 1951-((x-96)>>1). Costa corrigida em x565..567, 600..603, 1493..1495 e 2261..2263. Mesmo apoio para pouso e recuo. Sementes e paredes mantêm consultas anteriores. build/terrain237.cmd passou 202 verificações C.
- Limites: sem equivalência integral do movimento PCE. Quedas estáticas não medem toda a dinâmica do impacto. A grade ainda omite apoios secundários (ex. x163 y1008 na cachoeira e x1532 y208 na costa). O primeiro full NTSC confirmou recuo em x113 y1943. O primeiro PAL perdeu as três vidas. Ajustados comandos via build/start237c.py, depois replays desde boot sem restauração ou edição de HP.
- pwsh -File build/t237.ps1 NTSC e PAL. build/run237.ps1 por região, full,power,soldier, repetido full com novos comandos. Genesis Plus GX, seis aprovações, pico 56, floresta na segunda vida com 18 HP NTSC e 15 PAL (entradas diferentes). tools/check_stage2_recoil.py nos full de build/stg1a-rooftops-20261212/t237-{NTSC,PAL}: 17/18 impactos, 250/260 passos aéreos, 9/11 pousos, costa x1749/1748 y194 conforme PCE. 55 referências presentes em cada CUE. dist preservado.
- SHA-256 ISO NTSC B0E4B921178E39CC8D896B5D20696B256C1D680436B4C978B322320189F88BA1 e PAL 2F5F238D979457D5A59EB64461404D3686326A164E03D1F2A2EA1B8A23A7F24E.

### T238 — apoios secundários da costa e da cachoeira

- STG2A local setor 344, probe_phase2.capture e probe_phase4_floor.drop. Corrigido tools/probe_stage2_landings.py para reinicializar a câmera ao cruzar páginas. O Y208 em X1532 de T237 era artefato de X local negativo. Em build/land238.txt, vão até 1535 e Y144 a partir de 1536. Cachoeira Y1008 em X163..221, sem estender a borda até a rampa X159.
- coast_full.h e stage2_state.c usam apoios ordenados para pousos, recuo e retomada. Pisos Y224 e 288 sob o penhasco, sobreposição 256/288/352, rampa sob plataformas altas até Y320 e bordas dos apoios em 432. Removido falso degrau Y336 em X1920..1967 após quatro alturas de queda. stage2a2_state.c inclui o apoio de 1008. Mantidas consultas anteriores de paredes e projéteis.
- python tools/probe_stage2_shelves.py > build/compare238b.txt e build/terrain238b.cmd (MSVC, tools/check_stage2_shelves.py). 1234 quedas nativas, 3330 verificações C sem divergências nas faixas medidas. A coleta final juntou compare238.txt e guard238.txt. A rota de campanha não pousa em Y1008, coberto pelo teste direto. Sem alegação de equivalência de todos os contatos laterais ou de movimento quadro a quadro.
- Imagens finais via build/t238b.ps1 NTSC e PAL. Genesis Plus GX via build/run238b.ps1 por região full,power,soldier e build/lower238b.ps1 por região lower. Oito aprovações incluindo retorno de 368 para 256. Pico 56 cores. Floresta com 18/15 HP nas rotas full e lower, comandos regionais de T237. tools/check_stage2_recoil.py nos full confirmou 17/18 impactos, 250/260 passos aéreos e 9/11 pousos. build/stg1a-rooftops-20261212/t238b-{NTSC,PAL}/valis3.cue com 55 referências presentes em cada. dist preservado.
- SHA-256 ISO NTSC 7EDFA9FA680539EE09D4BF471B8EA01B7807845DFC6D4F2B152CB6998A3261D1 e PAL A1B22C755EAAFAD07C1A6CCA9343D847AB52A02F98392D59121943544333B688.

### T239 — paredes laterais STG2A

- tools/probe_stage2_walls.py usa a mesma mídia local TJCD0009, faixa 02 INDEX 01, setor 344 de RomProvenance, inicializador de probe_phase2.capture. Atualizações $47C9/$4CD9/$62AD com direção sintética, vx ±16 e vy controlados na entrada de $4CD9. RAM e MPR restaurados entre amostras. build/spans239.txt contém as 34 páginas usadas por emit. Rodar python tools/probe_stage2_walls.py para regenerar game/src/stage2_wall_data.h. 369 intervalos na costa e 66 na cachoeira. Varredura vertical a cada 8 px e busca por pixel nas transições detectadas. Intervalos menores podem escapar.
- stage2_wall.h restringe o deslocamento na fronteira percorrida, pelos pés antes do movimento vertical. Caminhada, salto, deslize e recuo usam o mesmo limite. Substituída inferência por altura da costa ampla. Cachoeira com centro entre 16 e 240. Trecho inicial antes de wide e sala do cume mantêm regras anteriores. Sem alterações nas sementes ou IA. A aproximação não reproduz ejeção de personagens já dentro da parede nem toda a aceleração do PCE.
- Primeiro teste caiu sob o penhasco final. build/last239.py e build/lastfloor239.txt confirmaram passagem por baixo e piso 192 até centro 2820. Corrigido coast_landing, início do piso alto em 2780 e final em 2916. Em tools/test_waterfall.py o controle agora repete um salto interrompido sem aguardar bloqueio e dispara da plataforma para a estrela de recuperação. Busca exploratória com savestates, testes finais desde o boot sem manipulação de HP.
- build/walls239.cmd executa tools/check_stage2_walls.py. 108 passos PCE com vy -10/0/10 nas duas faces e 756 testes C de passos de 1 a 3 px incluindo chegada exata e ultrapassagem. build/terrain239.cmd com build/compare239.txt de tools/probe_stage2_shelves.py confirmou 3812 testes para 1402 quedas. Passos maiores no C extrapolam o limite medido a 1 px. A verificação de recuo de campanha cobre os golpes observados, sem garantir golpes em todas as paredes.
- Imagens finais build/stg1a-rooftops-20261212/t239b-{NTSC,PAL}/valis3.cue por build/t239b.ps1. 55 referências presentes em cada, dist preservado. Genesis Plus GX via build/run239b.ps1 por região full,power,soldier e build/lower239b.ps1 por região lower. Oito testes passaram, 56 cores no pico. Floresta na segunda vida com 18/15 HP em ambas as rotas, comandos específicos por região. tools/check_stage2_recoil.py full NTSC/PAL 17/18 impactos, 302/298 passos aéreos, 10/11 pousos. lower 18/18 impactos, 336/295 passos, 11/11 pousos.
- SHA-256 ISO NTSC 709B24F2A0809F4AC719B267B87DA542E45D0CF46AC7D830A0AA0AFD1A15D6C9 e PAL 71F5C2D5CCC6F0AC4FEEF907B6DA81482183D3A5BD40FB3F8130DBD28A047E66.

### T240 — movimento horizontal e expulsão

- Implementado neste checkout sem commit, preservar dist e alterações locais. tools/probe_stage2_walls.py aceita neutro. tools/probe_stage2_motion.py gerou game/src/stage2_eject_data.h de build/eject240.txt com STG2A local 344 como T239, centros de meios blocos, excluindo margens de 16 px das páginas por clamp da câmera. stage2_motion.h integra velocidade $24B9 ±4 até 20, inversão brusca, soltar reduz 1, fração $238A, máximo 1,5 px. coast_full.h, stage2_state.c e stage2a2_state.c aplicam expulsão e aceleração. Summit separado. build/motion240.cmd passou 314 comparações nativas de velocidade, fração e expulsão neutra. Sem garantia em todas as emendas ou com comando durante expulsão.
- build/t240.ps1 NTSC e PAL gerados, build/cue240.py usa WAVs locais de dist (t223-build removido), 55 referências ok. build/stg1a-rooftops-20261212/t240-{NTSC,PAL}/valis3.cue. power e soldier passaram em ambos. tools/test_waterfall.py recalibrado para velocidade menor, rota pela praia inferior, segunda vida por busca build/start240.py e build/search240.py, planos search10/plan.json já aplicados. Corrigido limite do teste de recuo 8..232.
- O segundo raio tinha 223/240 fases. No fim do trecho em 1088 o controle espera a coleta e em PAL ajusta os dois saltos seguintes (busca build/end240.py). Sem reduzir os asserts. Desde o boot, Genesis Plus GX, pwsh -File build/run240.ps1 NTSC full e pwsh -File build/lower240.ps1 NTSC lower, repetidos com PAL. Quatro rotas até a floresta, segunda vida, 1 HP NTSC e 10 HP PAL na saída da cachoeira, ambos os raios 240/240. Pico de 56 cores nos oito testes.
- tools/check_stage2_recoil.py full/lower NTSC 24/24 impactos, 376/378 passos aéreos, 13/13 pousos. PAL 20/20 impactos, 262/264 passos, 10/10 pousos. build/motion240.cmd reconfirmou 132+182 passos.
- SHA-256 ISO NTSC A6E4414B65D4BA48C5BF26BAF6039D294EB3E5489CF4B66B054D1254BA511761 e PAL 51A905EC7DE3C1D154FB2E2FBC84903467CA5512F363289AB59B2D4F7D1302E1.

### T241 — emendas e expulsão com direcional

- Mesmo STG2A TJCD0009 do T239 (RomProvenance, faixa 02 INDEX 01, setor 344, 40 setores de 2048 bytes). python tools/probe_stage2_contacts.py gera game/src/stage2_contact_data.h via $417E/$5F64, MPR2/3 $80/$81, MPR5/6 $86/$87. Máscaras de paredes e rampas de 16 px incluem as três linhas acima da sala. O mapa de expulsão neutra do T240 fica como histórico.
- stage2_motion.h, coast_full.h, stage2a2_state.c reproduzem a projeção vertical usada no teste horizontal ($4AB2, $4C12), a ordem esquerda/direita e o realinhamento do centro ($4C41), a anulação da velocidade só para o lado bloqueado antes do passo, preservando a fração, e o limite inferior ($4E47). A câmera de teste foi reposicionada nos dois eixos para separar emendas internas de limites da tela. Exemplo na cachoeira, centro 64, pés 200, partindo do repouso, direita resulta em centro 72 com velocidade zero e esquerda em 71 com velocidade -4 e fração 224.
- build/contacts241.cmd roda tools/check_stage2_contacts.py. Zero diferenças em X, velocidade e fração nos 24768 passos da costa e 8640 da cachoeira. Varredura amostral com RAM e bancos restaurados, cinco velocidades iniciais alternadas e neutro/esquerda/direita em cada ponto. build/motion240.cmd passou 228+278 passos incluindo 16 séries de 12 quadros com direcional mantido e Y fornecido pelo PCE. build/walls239.cmd passou 252+504 verificações. A comparação cobre o movimento horizontal com jogador em pé, sem reivindicar paridade vertical, de deslize ou recuo. Estes dois últimos mantêm o limite de travessia T239. Trecho antes de wide e cume separados.
- build/t241.ps1 por região, build/stg1a-rooftops-20261212/t241-{NTSC,PAL}/valis3.cue com 55 referências presentes por imagem e WAVs locais de dist. Genesis Plus GX desde o boot, pwsh -File build/run241.ps1 NTSC full,power,soldier e pwsh -File build/lower241.ps1 NTSC lower, repetidos para PAL. Busca exploratória build/search241.py com estados salvos, sequências finais de controle em tools/test_waterfall.py sem editar RAM nem reduzir asserts. Oito testes passaram, pico de 56 cores. Quatro rotas até a floresta, dois raios 240/240, saída da cachoeira na segunda vida com 9/3 HP em NTSC full/lower e 3/3 em PAL. tools/check_stage2_recoil.py NTSC 19/22 impactos, 306/301 passos aéreos, 9/10 pousos. PAL 21/21 impactos, 305/307 passos, 9/9 pousos.
- SHA-256 ISO NTSC FCE9DDD3C7FF9CC67116C92EB57647A6F32AAC9F72351324BBC3C03B7A8C5E1E e PAL 7BCB39575701171D7C6048792EE06B13988D32CBDE1F7DE6934F02F584445AE5.

### T242 — retomada da fase 2, transferência aos 60%

Pedido do usuário “continue a fase 2”. T241 concluído, sem novos escritores identificados. Mesmo checkout com alterações locais sem commit e dist a preservar. Próxima frente proposta a partir das lacunas do T241: medir movimento vertical de salto, queda e pouso na costa e cachoeira, incluindo salto curto e sustentado, aplicar correções comprovadas e testar PAL/NTSC. Começar por tools/check_stage2_contacts.py, tools/probe_stage2_contacts.py, game/src/coast_full.h e stage2a2_state.c. Usar os comandos T241 acima em pastas novas. Nenhuma mudança de jogo do T242 feita antes da transferência.

### T242 — gravidade, saltos e contato vertical em STG2A

- Mesma mídia TJCD0009 local e RomProvenance do T241, faixa 02 INDEX 01, setor 344 × 2048, 40 setores. tools/check_stage2_vertical.py usa capture de probe_phase2 e restaura RAM e MPR por ensaio. Executa $47C9, $4CD9 e $62AD do HuC6280 com I pressionado por 1, 2, 3, 4, 8, 19 e 40 atualizações e quedas livres de 32 e 48 px, no plano X=2880, Y=160 e no plano X=88, Y=2496 da cachoeira. São testes de rotina com posição inicial controlada.
- $24A0 em meios pixels, impulso −5 por até 19 atualizações, incremento de 1 pulando o zero, arredondamento para baixo e deslocamento limitado a 5 px na queda. Toque sobe 9 px, sustentado 63 px. No sustentado os pés passam 2 px do piso e voltam ao apoio no passo 42. Queda de 32 px passa 3 px e pousa no passo 13. A de 48 passa 2 px e pousa no 16. game/src/stage2_vertical.h usa quartos de pixel para StagePhysics. coast_full.h e stage2a2_state.c consultam o intervalo da descida anterior na curva original. O recuo continua em hurt_vertical.
- Limite de fidelidade. A geometria atual exige mais de 63 px. T242b partindo de X=280, Y=448 com a curva original atingiu Y=416 e caiu antes de Y=336. T242d na volta de X=2022, Y=368 atingiu Y=352 e caiu antes de Y=256. T242e mantém o arco estendido após quatro atualizações de botão nas decolagens da costa com X do port em 220–335, 1200–1311, 1984–2047 apenas em Y=368, 2312–2419 e 2520–2615. Desníveis observados de 112, 128, 112, 121 e 128 px. Na cachoeira, a subida principal abaixo da plataforma Y=176 conserva o arco estendido para desníveis de 80–144 px. Nesses trechos, após quatro passos, a campanha recupera quatro pixels em quatro passos e conserva a gravidade e o pouso antecipado anteriores para o salto longo. Toques até quatro passos e saídas de borda sem salto usam a curva medida também nesses trechos. O início antes de wide continua separado. Falta identificar a mecânica ou os apoios de uma travessia contínua original no PCE para eliminar as extensões.
- build/vertical242.cmd compila o teste C com vcvars64 e executa as comparações. Zero diferenças nos 336 passos de salto e 58 de queda em planos, incluindo velocidade e ajuste de pouso. O ensaio C usa a curva de 19 passos nas duas salas para os sustentados, independentemente do seletor de extensão da campanha. Passar os diretórios full e lower como argumentos verifica diretamente os CSV do Genesis Plus GX em X≈997, 1918 e 2908. tools/test_waterfall.py mudou apenas os controles em relação ao T241. Busca exploratória em build/seek242.py e verificações finais desde o boot.
- Validação T242e. pwsh -File build/t242e.ps1 NTSC, pwsh -File build/run242e.ps1 NTSC full,power,soldier e pwsh -File build/lower242e.ps1 NTSC lower, repetidos com PAL. Genesis Plus GX, oito testes aprovados, pico de 56 cores. As quatro rotas chegaram à floresta, saída da cachoeira com 3 HP em NTSC e 5 em PAL, dois raios 240/240. Comparação direta de pés e apoio na costa, 68/68 quadros por rota, 272/272 ao todo. tools/check_stage2_recoil.py full/lower NTSC 22/22 impactos, 276/272 passos aéreos, 9/9 pousos. PAL 21/21 impactos, 293/293 passos, 8/8 pousos.
- build/stg1a-rooftops-20261212/t242e-{NTSC,PAL}/valis3.cue. Todas as 55 referências conferidas em cada CUE, com WAVs locais de dist. SHA-256 das ISOs NTSC 4653DB7C059D98CAC0F999613273B41324BC36489C21B1A4076C52FD55C5CA5A e PAL AC37552CD515BA30B58B08CE44E81B1CCCE97D4325F7AC82336FAD59B8E404CE. dist preservado.

### T243 — subida original da costa e cachoeira

- Pedido em português para continuar a fase 2, eliminar as extensões artificiais de salto e testar NTSC/PAL no mesmo checkout. Preservar dist, 61 cores, alterações locais, sem relaxar asserts. Transferência aos 60% pela skill valis-pce-port.
- Mesma origem do T242, TJCD0009 faixa 02 INDEX 01, bloco STG2A setor 344, 40 setores de usuário de 2048 bytes. Rotinas $4982..$49B0, $4BF9 e $4CE8, MPR2/3 $80/$81. Cima + I sem esquerda/direita no primeiro passo grava $18 em $239B, demais casos $12. Contando o primeiro impulso, 25 ou 19 atualizações de −3 px, altura de 81 ou 63 px. Direcional horizontal pode entrar no segundo passo. $24A0 satura em 99. Removidos os limites por zona e o ganho compensatório do T242 em game/src/stage2_vertical.h, coast_full.h e stage2a2_state.c. build/vertical242.cmd executa tools/check_stage2_vertical.py, 524 passos de salto incluindo Cima e Cima+direita e 58 de queda sem divergência.
- Costa. build/edge243.py, $47C9/$4CD9/$62AD, margem em Y=432 até centro X=2404 e a partir de X=2460. A rota usa Y=416 antes de 336, Y=288/224 antes de 160, volta de 368 por 352/288 na rota inferior. Após 432 passa por 384 e 320, retorna à esquerda pela rampa, salta em X≈2250 até 160 e cruza por cima. Rotas de controle verificadas no port com mecânicas medidas, sem alegar reprodução de uma partida contínua PCE.
- Cachoeira. tools/check_stage2_lifts.py executa $53F1 e $5259 sobre os registros $A03C..$A094, MPR5 $85. Três plataformas X=48/128/192, Y base 1552/1280/1008 na sala. Meio pixel por passo, extremos +48 e −32,5, período 322. 645 passos por plataforma e 25 limites de contato no original. As plataformas do port carregam o jogador e reutilizam pedras locais da cachoeira na VRAM como aproximação gráfica. A posição em tela é inteira. Não verificada a fase exata do relógio na transição original de sala.
- Builds pwsh -File build/t243.ps1 NTSC e PAL em build/stg1a-rooftops-20261212/t243-{NTSC,PAL}/valis3.cue. Testes pwsh -File build/run243.ps1 NTSC full,power,soldier e pwsh -File build/lower243.ps1 NTSC lower, repetidos em PAL. Busca exploratória de entradas com estados em build/b243.py e build/p243.py. tools/test_waterfall.py executa o replay final desde o boot, sem alterar RAM. Janela aumentada para 14500 devido à rota mais longa.
- Final T243b substitui T243. build/third243.py provou que Y=1008 em X=192 deixa de sustentar após 64 passos. Removido o falso piso fixo da terceira plataforma. build/c243.py buscou novos controles. Scripts t243b.ps1, run243b.ps1 e lower243b.ps1 em build, mesmos comandos acima. Oito testes passaram no Genesis Plus GX desde o boot, pico 56 cores. Quatro rotas até a floresta. build/live243b.py confirmou apoio nas três plataformas, terceira em Y=1010 NTSC e 1001 PAL. Primeiro salto alto de 416 a 335, pouso em 336. build/confirm243b.log registra recuo e 68/68 quadros verticais por rota.
- build/stg1a-rooftops-20261212/t243b-{NTSC,PAL}/valis3.cue, 55 referências por disco com WAVs de dist preservados. SHA-256 ISO NTSC E1C036813220AE45959CB176E52EF3E053BE0EA81F66C9A04951E8A4D473A91F e PAL EE32B659C48C8C601BF8CCAAECD519C5E5648DBF446B964A99BF776F29662314.

### T244 — início, transferência aos 60%

Pedido explícito: corrigir as cores da Yuko na cachoeira com fidelidade ao PCE, limite 61 cores e testes PAL/NTSC. T243b é a base final. Nenhum arquivo do jogo alterado para T244 até aqui. Working tree local com alterações anteriores sem commit, preservar dist. A captura do usuário e os PNGs de build/view243/frame-7100.png e frame-7400.png na demonstração T243 mostram Yuko preta, frame-3000.png normal na costa. Verificar T243b antes da correção. Em game/src/stage2a2_state.c draw_actor usa paleta 3. Investigar conteúdo de room_actors e room_palette na origem, após DMA e durante o jogo. Conferir paleta com PCE e evitar regressões nos demais sprites e HUD. Usar pastas novas T244 a partir de build/t243b.ps1, run243b.ps1 e lower243b.ps1. Nenhum escritor do T244 ativo.

### T244b — cores da Yuko na cachoeira

- T243b reproduz a silhueta da captura enviada. Genesis Plus GX NTSC, quadro 7400, build/probe244.py e after244.py, before244.bin e after244.bin. build/check244.py confirmou os 432 tiles da Yuko idênticos na Word RAM e VRAM antes e depois. build/cram244.py mediu divergência nas posições 50–63 da CRAM, também corrompidas no cache da BIOS em $FFFB80. Depois, 64/64 corretas em ambos. Mesmos recursos locais do T243b, sem nova extração. tools/test_stage_palette.py passou nos oito testes, incluindo a conversão da linha PCE 336–351 da costa compartilhada com a cachoeira. Mantida a quantização do Mega Drive.
- game/makefile usa stage1a_init.s também para stage2a2, com ponteiro salvo em game/src/stage2a2_state.c. Pilha em $FFF500 durante main, restaurada na saída. tools/test_waterfall.py compara as 64 palavras do cache após 30 quadros. O primeiro ensaio T244 copiou Makefile com caixa errada no Linux e o teste pegou a falha. Usar T244b.
- pwsh -File build/t244b.ps1 NTSC, build/run244b.ps1 NTSC full,power,soldier e build/lower244b.ps1 NTSC lower, repetir PAL. Oito testes passaram desde o boot. build/audit244.py, pico geral 56, cachoeira 54 em full NTSC 5657 e PAL 5585, lower NTSC 5897 e PAL 5826. Conferência visual dos PNGs full/frame-7100.png e frame-7400.png, quadro 3000 idêntico ao T243b nas duas regiões. A execução não é idêntica quadro a quadro, inclusive X da Yuko um pixel à direita em NTSC 7400. Sem alterações nas rotinas de movimento.
- build/stg1a-rooftops-20261212/t244b-{NTSC,PAL}/valis3.cue, 55 referências verificadas por disco, dist preservado. SHA-256 ISO NTSC BA4195D37FA248FCB160A90C980B36F2117C2982773DAD73CB4D8BA8EDEC9248 e PAL 0B884A759C48D6F437F22D5F011516FF8537548B721D96A3AB8AAA3DE0684128.

### T245d — floresta STG2B, HUD e passagem para o lago

- TJCD0009 faixa 02 INDEX 01, RomProvenance.STAGE_SECTORS STG2B 384, 40 setores de 2048 bytes, usuário +0xC0000. MPR2/3/5 $80/$81/$85 em probe_phase2.capture((384,0,0,0)). BAT de build/phase2/384-0.npy, Mednafen .mc2 local e build/stg2b-transition-audit-20261205/transicao-pce-nativa/2296.png. O T244b full/frame-10000.png herdava VSRAM da cachoeira e mostrava árvores cortadas com faixa preta.
- tools/pack_forest.py e game/res/gfx/forest.bin usam BAT 7..29 das 12 páginas no plano A, sem a repetição artificial das primeiras 24 colunas. Aproximação por menor erro RGB por tile com as quatro linhas .mc2. 250 tiles incluindo preto opaco do plano B sob a janela. Rolagem horizontal única, sem afirmar equivalência da câmera em todos os quadros. VSRAM zerada no carregamento, deslocamento visual +16 comum aos atores e itens, sem alterar física.
- game/makefile e game/src/stage2b_state.c usam a pilha protegida na floresta. Janela de 40 px, tiles 864..904, HP/MP com meia célula e comprimento da espada por nível. TIME, ícones e demais detalhes estáticos da captura, sem temporizador nem carga dinâmica. T245b revelou invasão do HUD no quadro 3543, corrigida pela máscara do plano B. T245c apagava a tela em plena varredura NTSC no quadro 3954. T245d sincroniza a saída e confere o quadro inteiro. stage2b_state_res.s e lake_res.s substituem só a pose 3 fragmentada de Yuko pelo mesmo descritor $86C3 do STG2A, mantendo cores STG2B. Aproximação até capturar o golpe ativo na floresta.
- pwsh -File build/t245d.ps1 NTSC e PAL, pwsh -File build/run245d.ps1 NTSC forest,return,full repetido em PAL. Genesis Plus GX, seis aprovações. tools/test_forest.py --source e --source --backtrack --cham verificam os 22 registros, 10 quadros de inimigos, 32 passos de salto, mira, HP visual (11 e 9 valores), sete encontros do lago e chegada a STG2C com ambas. full percorre costa e cachoeira até a floresta separadamente. tools/test_stage_palette.py 8/8. build/audit245.py conferiu 51 cores na floresta em ambas (3757 e 4365), máximo geral 56, PNGs 3000 e 7400 idênticos a T244b. Comparação visual em full/frame-10000.png, forest/forest-54.png e forest/exit-3954.png.
- build/stg1a-rooftops-20261212/t245d-{NTSC,PAL}/valis3.cue com 55 referências por disco, dist preservado. SHA-256 ISO NTSC 091ca18eec452820cd8e8ebc3c3c7d728841a2370ce4f5e4eff7d47b2c769f55 e PAL 9eb0d865b33f55a120aaa725b0a93d338b965d4b6e2a64b329cfcce0bdf2e34b.

### T246 — Yuko azul, golpe, TIME e carga na floresta

- PCE TJCD0009, mesma proveniência STG2B do T245d, MPR2..5 $80/$81/$82/$85. Mednafen standalone transicao-pce-nativa/2296.png mostra TIME 400. O estado ending.mc0 dessa passagem traz Cham ativa, confirmada pelo chicote em build/pce246/30.png. O núcleo fast rejeitou o estado. Usado Beetle PCE mednafen_pce_libretro.dll de build/accurate246 (Libretro buildbot Windows x86_64), BIOS e CUE locais. RUN em 3..4 e II em 147..149, quadros base zero, sem escrita na RAM. Ver build/sword246/{148,153,155,160}.png. SAT linha 5 em 147..169, poses de 4/4/3/12 passos. O descritor $86C3 é a segunda pose. O comparativo binário confirmou as nove poses comuns e todas as cores VCE 336..351 de Yuko contra STG2A. As três poses adicionais estão em forest_yuko.bin. A onda separada da linha 6 não faz parte da pose.
- Reprodução: python tools/pack_forest_yuko.py build/repro246 --out build/check246 --capture build/accurate246/mednafen_pce_libretro.dll build/accurate246 "CUE local TJCD0009" build/stg2b-transition-audit-20261205/transicao-pce-nativa/ending.mc0 (usar pasta nova). Conferidos forest_yuko.bin e forest_gauge.bin byte a byte. Testa as duas linhas BAT da espada nos 44 estados de 0 a 43 e as viradas 395→394→393 nos quadros 192/252. tools/pack_forest.py substitui a linha vermelha por Yuko na floresta e no barco. A seleção de Cham no barco mantém a própria paleta.
- game/src/stage2b_state.c e recursos .s. TIME inicia em 400 ao carregar a floresta, satura em 000, sem gravar contador no save nem impor morte nova. Lâmina avança em quartos de tile desde o ataque aceito. Nível 1 medido, demais seguem a largura do port (13/16 células mais ponta). Indicador e animação apenas, dano e alcance existentes preservados, onda à distância ainda pendente. Ataques novos podem reiniciar a sequência. VRAM 905..932 dígitos e lâmina, 1000..1143 poses exclusivas da floresta. Relógio e animação em 60 passos/s com acumulador 6:5 no PAL.
- pwsh -File build/t246.ps1 NTSC e PAL, pwsh -File build/run246.ps1 NTSC forest,return,full,hud e repetir em PAL. Genesis Plus GX, oito execuções aprovadas, incluindo Yuko e Cham no lago. tools/test_forest_hud.py, entrada de ataque em 2454, carga completa 2497/2490, TIME a cada 60/50 quadros, ordem SAT, faixa de cabelo azul e enchimento visível. tools/test_stage_palette.py 8/8. build/audit246.py confirmou 52 cores na floresta nos quadros 3757 e 4365 em ambos, máximo geral 56, costa 3000 e cachoeira 7400 idênticas ao T245d. Capturas em hud/frame-2460.png e full/frame-10000.png.
- build/stg1a-rooftops-20261212/t246-{NTSC,PAL}/valis3.cue, 55 arquivos conferidos por disco. SHA-256 NTSC da6d96d15f18995db9619328c478bacafad991ae88bfbfcfc74b3f199e618ea1 e PAL 73a5c714de1f2516c43279501b19bc14e311c96393208c91c01dc54bdf176c5a. dist preservado.

### T247 — medição inicial, transferência aos 60%

Pedido “Bora fazer o T247 então, implementa a onda de energia da espada da Yuko na floresta, ajusta o dano conforme a carga e salva o contador de tempo. Deixa o mais fiel possível ao PCE, respeita as 61 cores e testa em PAL e NTSC.” Mesmo checkout, T246 acima concluído, preservar dist e todas as mudanças prévias sem commit. Nenhuma edição no jogo para T247 ainda. Sem escritor ativo.
- Rodado python build/probe247.py (novo, local), Beetle PCE e mesmo estado STG2B do T246. RUN 3..4, II no 147 e depois de 23/24/25/32/42/43/44/60 quadros. build/measure247/*.csv registra SAT da onda VCE linha 6, *.ram tem 90 quadros de 8192 bytes cada desde o ataque inclusive e 24-0.bin, 24-24.bin etc estados completos. Onda cheia visível passos 0..22, primeiro X=42 (centro de Yuko 32), Y=156 e 188 em coordenadas SAT menos 32/64, padrões 864/872, +2 px/passo. Segunda entrada com intervalo 23 não saiu, com 24/25/32 saiu por 7 quadros. Nos intervalos maiores não saiu neste cenário, investigar dano recebido antes de concluir. $2A52 passa de 3 a 2 no instante do segundo disparo, verificar significado e HP inimigo.
- Próximo: medir dano, adaptar stage_pickups.h (STG2A/queda tem waves e pares de dano) e stage2b_state.c só floresta, usar gráficos da onda do PCE. CLOCK_START em campaign_items.h é 300*60, forest_time começa em 400. Conferir validações de scene_save.h, scene_save_format.h, spx.c e compatibilidade dos saves. Testar persistência real, recarga e ondas. Copiar scripts de build t246.ps1, run246.ps1 e cue246.py para pastas T247, incluir arquivos novos no Docker e recompilar inclusive sub-CPU. Rodar rotas T246 sem relaxar asserts e testar PAL/NTSC e 61 cores. Manter transferência 60%.

### T247 concluído — onda da Yuko, carga e TIME na floresta

- STG2B, mesma mídia TJCD0009 e replay do T246. build/measure247/24-0.bin, VRAM SAT 864/872 linha 6, 16×48. Conferidos os 384 bytes após remapear os seis tons para 13/12/11 da linha 3 com a conversão de tools/pack_stage2_wave.py. Reuso de stage2_wave.h em 976..987, sem nova paleta. Primeiro X relativo ao centro +10, avanço 2 por passo, nível 1 cheio/parcial 23/7 passos. Em PAL a onda cheia aparece em 19 quadros (primeiro passo conta na fase 6:5). SAT no teste HUD de 2450 a 2500, pico 4 sprites e 112 pixels por linha nas duas regiões.
- stage2b_state.c e stage_pickups.h. Dano parcial/cheio 2/3, 3/4, 4/6. A carga acompanha a ponta do HUD (43/55/67). Valores superiores e alcance seguem o modelo de Yuko existente. PCE $2A52 mostra 3 e 2 no nível 1, sem prova independente da perda de HP por espécie. Colisão usa o corpo 16×16 do port. Barco conserva ataque anterior.
- campaign_items.h, scene_save.h, scene_save_format.h e spx.c. Palavra v3 com marca $8000 para ticks restantes da floresta, inclusive zero. Saves antigos sem marca iniciam em 400. CONTINUE recupera fração do segundo, reinicia fase PAL. tools/test_scene_save_format.c aprovado em GCC Alpine 3.20 com limites atuais de 12 telas, versões antigas, zero, máximo e rejeição fora da cena.
- pwsh -File build/t247.ps1 NTSC, build/run247.ps1 NTSC hud,return,forest,full e build/levels247.ps1 NTSC wave1,wave2,wave3, repetir PAL. Genesis Plus GX, 14 execuções aprovadas. tools/test_forest_wave.py injeta nível e alvo de 10 HP, verifica perda real para as seis combinações e START 2520, CONTINUE 2880, ticks iguais antes/depois (23834 NTSC e 23781 PAL na rodada dos três níveis). HUD sem escrita em RAM, capturas hud/frame-2464.png. tools/test_stage_palette.py 8/8. build/audit247.py, floresta 52 cores em 3757 e 4365, pico geral 56 em NTSC 3467 e PAL 5145. Cada CUE referencia 55 arquivos existentes, depende das faixas de dist preservadas.
- build/stg1a-rooftops-20261212/t247-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC 2a01202bad72183e97ac649583270f287dc5e351d681a689e708349744e03487 e PAL ae2825203d6b91a8b5c0422543cacd0459d00a7fcb55d63bc98c8ab855718c6d.

### T248 — onda de Yuko nos níveis 2 e 3, STG2B

- pwsh -File build/pce248.ps1 usa tools/probe_forest_wave.py com TJCD0009 e o mesmo CUE/estado de transição do T247. Beetle PCE, MPR FF F8 80 81 82 85 83 00. Nível e carga controlados em $238C/$2390/$2391, II no 147. $489C compara com $2B após incremento, inclusive níveis 2 e 3 (41→42 parcial, 42→43 cheia). A barra ainda cresce até 55/67. Onda de raio 2×22. Na ordem 2 parcial, 2 cheia, 3 parcial, 3 cheia, duração 15/31/23/39 passos, último centro a 46/78/62/94 px do centro de Yuko, força 3/4/4/6.
- Código HuC6280 do setor 384 da faixa 02, mesmos dados de pack_forest. $56D2 e $584D inicializam registros 12..33, $C41C/$C446/$C795 medem HP e bordas em ambos os sentidos com os parâmetros dos disparos reais. Varredura isolada com alvo alinhado e chamadas de áudio omitidas. build/pce248-records.csv, 88 medidas. build/pce248.csv agrupa resultados idênticos por classe. Alcance em pixels entre centros na horizontal, com sobreposição vertical e sem corte de câmera.
- Classe 3 (2 registros, 12 HP), raios combinados 2×22, alcance 48/80/64/96. Classe 4 (7, 3 HP) e 5 (7, 8 HP), 14×26, alcance 60/92/76/108. Classe 6 (6, 6 HP), 10×44, alcance 56/88/72/104. Perda igual à força limitada ao HP restante.
- stage2b_state.c, stage_pickups.h e forest_actors.h. Carga forte em 43, offsets verticais relativos aos pés 0/-16/-16/-24. Proteção inicial dos voadores enquanto delay > 0. $C717 preserva a onda FF. Máscara de contatos por onda evita atingir de novo o mesmo alvo durante o voo, limpa na reutilização do slot. É uma aproximação do último slot registrado em $291F. Flash de impacto de 10 quadros NTSC ou 8 PAL. Movimento dos inimigos mantém cadência anterior do port.
- Genesis Plus GX, pwsh -File build/t248.ps1 NTSC, build/run248.ps1 NTSC hud,forest,return,full, build/levels248.ps1 NTSC wave1,wave2,wave3 e build/range248.ps1 NTSC range, repetir PAL. 16 execuções passaram. tools/test_forest_range.py usa alvos controlados na RAM, verifica HP no limite e 1 px além em X e Y, perfuração de dois alvos, proteção e ausência de dano duplo. Pico 50 cores no quadro 3303, 7 sprites e 208 pixels por linha nessa bateria. tools/test_forest_wave.py agora usa alvo explícito de classe 3. CONTINUE preservou ticks em todos os níveis.
- tools/test_stage_palette.py 8/8. python build/audit248.py, floresta 52 cores em NTSC 3758/4366 e PAL 3757/4365, geral 56 em NTSC 3467 e PAL 5145. Sem alteração de gráficos, VRAM ou CRAM. Capturas range/pierce.png. build/stg1a-rooftops-20261212/t248-{NTSC,PAL}/valis3.cue, 55 referências válidas por disco, dist preservado. SHA-256 ISO NTSC 2c2992274dece5c253cdb19dd7f5c151284523b144988e7e71a7d53a310a11d6 e PAL f90ee4f3ad6dbc37a7cabfc4fb2dc109505a866ba6c2172008c4b9cee200ac92.

### T249 — duas ondas da Yuko, perfuração e repetição de impactos

- pwsh -File build/pce249.ps1, tools/probe_forest_dual.py, mídia TJCD0009, CUE, transição e MPR do T248. Beetle PCE com nível 3 e carga inicial 67 controlados na RAM, II em 147 e +12/23/24/30. Com e sem velocidade, 12 e 23 recusados, 24 aceito. Velocidade acelera carga em 1/2 unidade por passo, sem reduzir o intervalo. Em +30 a segunda onda tem força 6 com velocidade e 4 sem. Em +24, slot 9 cheio e 8 parcial coexistem de 24 a 38 inclusive, distantes 48 px. O slot 9 some no passo 39 e o 8 no 47.
- build/pce249.csv, 128 amostras da rotina HuC6280. Setor 384, classe 3 registro 22 duplicado em dois slots com 60 HP de teste. $584D atualiza flash, $C41C/$C446 percorrem os tiros do maior slot ao menor. $291F por alvo, $FF sem contato. Após o acerto, 10 passos até nova elegibilidade. Mesmo slot sobreposto não repete, mas outro slot pode atingir. Um intervalo sem toque durante o flash preserva o último slot. Em varredura elegível sem toque, libera o mesmo slot para reentrada. Série flight com distâncias naturais a partir do segundo disparo e alvos introduzidos a 64 px, ambos perdem 6 e depois 4. Nas demais séries, posições e duração controladas para isolar a regra. Sobreposição prolongada artificial, slots 9/8/9/8 nos passos 0/10/20/30 e HP 54/50/44/40.
- game/src/forest_actors.h, stage_pickups.h, stage2b_state.c. Floresta usa dois slots estáveis e um último slot por inimigo, reiniciado no spawn. Avanço simultâneo por passo, inclusive no PAL 6:5. Substituídas as máscaras do T248. Intervalo de disparo 24 NTSC / 20 PAL. Carga acelerada com item. Lago e rotinas de onda da costa e cachoeira separados.
- pwsh -File build/t249.ps1 NTSC, build/run249.ps1 NTSC hud,forest,return,full, build/levels249.ps1 NTSC wave1,wave2,wave3, build/range249.ps1 NTSC range, build/dual249.ps1 NTSC dual, repetir PAL. Genesis Plus GX, 18 execuções passaram. tools/test_forest_dual.py compara HP, flash e último slot dos dois alvos com a referência PCE em 128 amostras NTSC e 108 PAL. T248 range passou com inicialização do último slot nos alvos sintéticos. CONTINUE preservou ticks nos três níveis. tools/test_stage_palette.py 8/8.
- build/audit249.py, floresta 52 cores em 3757 e 4365, geral 56 em NTSC 3467 e PAL 5145. Série dual 48 cores em NTSC 2749 e PAL 2740, pico 6 sprites e 128 pixels por linha. SAT dupla usa 976/984, linha 3, sem novos tiles ou cores. Conferência visual dual/two-waves.png. build/stg1a-rooftops-20261212/t249-{NTSC,PAL}/valis3.cue, 55 referências por disco, dist preservado. SHA-256 ISO NTSC 8ccb6610ba62f1d9ea6bdf914378c5bc00877c2734826351a1c0db2d4ad2e9b3 e PAL 5591825f72d936378209f02a1d8691d2dd93735e538f7de1962f751e2ca76d70.

### T250 — reação dos inimigos livres às duas ondas de Yuko

- pwsh -File build/pce250.ps1, tools/probe_forest_motion.py, TJCD0009, CUE e transição do T249. Beetle PCE MPR FF F8 80 81 82 85 83 00, nível 2 ou 3 e carga inicial controlados, II em 147 e +24. Coordenadas e parâmetros de ambos os tiros lidos a cada passo. Reprodução isolada no HuC6280, setor 384, registros 12..33, $56D2 uma vez por inimigo, $584D antes de $C41C, sem recolocar nem travar atores, áudio omitido. Origem da espada relativa a Yuko, alvo inicialmente 60 px à direita (44 para classe 3), 30 passos prévios para ativar os voadores. build/pce250.csv contém as 44 trajetórias. Teste controlado de combate, sem simular entrada contínua de direção.
- Passos a partir do primeiro disparo, base zero. Classe 3 fica no lugar por comportamento próprio. Impactos 12 e 36, HP 12→8→5 no nível 2 e 12→6→2 no 3. Classe 4 cai no passo 6. Classe 5 voa até 10, retoma em 20, atingida novamente em 30. HP 8→4→1 ou 8→2→0. Classe 6 recebe no passo 12. No nível 3 morre ali. No 2 começa o salto em 22, em piso plano sobrevive com 2 HP. Na descida do registro 12 a segunda onda mata no passo 31. O terreno altera a trajetória.
- game/src/forest_actors.h separa carregamento de movimento. $584D retoma pose e movimento no próprio passo em que o contador chega a zero. Cada subpasso PAL agora move inimigos antes das ondas. tools/test_forest.py observa o início de salto e voo mesmo quando o primeiro quadro cai entre duas atualizações PAL. Na volta PAL, comandos de ataque a cada 20 quadros para acompanhar a cadência da espada, preservada a verificação de travessia sem morte.
- Genesis Plus GX, pwsh -File build/t250.ps1 NTSC, build/run250.ps1 NTSC forest,return,hud,full, build/levels250.ps1 NTSC wave1,wave2,wave3, build/range250.ps1 NTSC range, build/dual250.ps1 NTSC dual e build/motion250.ps1 NTSC motion, repetir PAL. 20 execuções passaram. tools/test_forest_motion.py inicializa um ator por vez no trecho plano e deixa o jogo controlar o resto. Compara deslocamentos em 1/16 px, pose, HP e flash, registros 22/14/15/13, níveis 2 e 3, passos 0..48, 392 amostras NTSC e 328 PAL. As rotas normais cobrem os 22 inimigos. Não foi feita comparação subpixel individual de todas as rampas no GX. Capturas motion/l2-k6-28.png e motion/l2-k5-24.png.
- tools/test_stage_palette.py 8/8, build/audit250.py. Série motion 50 cores em NTSC 3120 e PAL 3115, 5 sprites e 128 pixels por linha. Floresta 52 em 3757 e 4365, geral 56 em NTSC 3467 e PAL 5145. Sem alterações em tiles ou CRAM. build/stg1a-rooftops-20261212/t250-{NTSC,PAL}/valis3.cue, 55 referências válidas cada, dist preservado. SHA-256 ISO NTSC cede9f248f2c8cbe40ff3024d0be628f616f735b66c748c8cf9bffc086964c92 e PAL bdaa8ebb601719573ba8a40d8b198c7b9a0c47b38e4d47784b45656c53b059fe.

### T251 — transferência de contexto antes da implementação
- Pedido de comparar trajetórias subpixel das rampas sob duas ondas, ajustar e testar PAL/NTSC, 61 cores, analisar https://www.youtube.com/watch?v=Zo4jsql5Wm4 e avaliar paletas da versão Mega Drive nas fases comuns. web.open não conseguiu abrir o vídeo. Tentar video-understanding e navegador. Nenhuma alteração T251 no jogo, sem processos ativos, checkout com trabalhos prévios sem commit. Preservar dist.
- Começar por build/pce250.csv e tools/probe_forest_motion.py (registros 12 e 24 em inclinação, 13 plano), game/src/forest_actors.h e streamed_corridor.h, tools/test_forest_motion.py. T250 acima tem comandos de reprodução e limites. Próximo passo medir o piso em Q4, comparar posições nativas por registro, corrigir e testar.

### T251 — rampas em Q4 e cenários do cartucho USA

- A referência é build/pce250.csv, extraída conforme T250. tools/test_forest_motion.py agora percorre os 22 registros de game/res/gfx/forest_actors.bin (+5632, seis bytes por registro), níveis 2 e 3. Alinha Yuko em RAM e isola um inimigo por vez com câmera já posicionada, 30 passos de ativação para voadores. O teste não reposiciona o inimigo após a inicialização. As ondas partem em 0 e 24 passos. É uma simulação controlada com o terreno de cada registro, não uma partida contínua nem uma transposição de todos os inimigos para a mesma rampa.
- game/src/forest_actors.h interpola o apoio em Q4 nos dois sentidos, inclusive no primeiro passo de salto. Ajustes 41 e -26 nas células de meia inclinação calibrados nos registros 12 e 24. Para classe 6 o teste de contato descarta a fração após calcular a distância. No nível 2, registro 12 desce 63/16 no primeiro passo, 135/16 no impacto e 141/16 ao saltar. No passo 31, dx=-276 e dy=-651 em Q4, HP 0. Registro 24 sobe 2/16 no passo 11, no passo 31 dx=-276 e dy=-806, 2 HP. tools/test_forest.py compara o arco em Q4, com deslocamento de 6/16 aceito quando PAL pula a decolagem. Não extrapolar a precisão além das posições, sentidos e 49 passos medidos.
- ROM local Valis III (USA)/Valis III (USA).md, GM T-49086 -01, SHA-256 6404ca8b868d3eaa8939a53ffc8a14e2c53dabdbf80fafcb23f99b5f3beca52a. No 68000, $17D2 indexa $1928, 30 ponteiros para descritores de 58 bytes. Campo +46 empilhado em $184C. $188A copia 16 palavras comuns de $31DE para $FFD700. $189A copia 48 do descritor para $FFD720. build/md251.py e build/gx251.py usam cópia temporária da ROM, redirecionando apenas o primeiro ponteiro para observar cada sala no Genesis Plus GX. build/rooms251.py compara as 48 palavras com RAM corrigindo ordem dos bytes. Todas as 30 confirmadas, incluindo sala 20 no quadro 1200. build/md251-rooms.csv lista quadros, ponteiros e destinos. build/rooms251.png em seis colunas, ordem 0..29. Escopo de paletas de entrada das fases, sem catalogar fades, retratos e cenas de história.
- Grupos confirmados de salas MD e equivalências de cenário inferidas pelas capturas. $1BB0 (0,1,4) cidade, $1C10 (2,3,25) cidade alta, $1DE0 (5) floresta, $1E40 (6) lago, $220E (7..10) fortaleza, $226E (11,12,26) muralha, $256C (13) castelo de gelo, $25CC (14,27) interior, $262C (15) salão com colunas adaptado para a prova de Nirvana Road, $2876 (16,28) labirinto exclusivo do MD sem destino, $2BC4 (17..20,29) cavernas de gelo, $2F0C (21..24) torres e galerias. A associação do salão à prova é visual, sem identidade exata de sala. As prévias de https://www.youtube.com/watch?v=Zo4jsql5Wm4 em intervalos de dez segundos mostram cidade azul noturna em torno de 8:00, floresta verde e ocre em 12:30 e lago azul-violeta em 14:10. Não foi feita reprodução contínua. Nenhuma cor foi extraída do vídeo.
- python tools/pack_md_backgrounds.py "Valis III (USA)/Valis III (USA).md" --report build/md251.csv --check confere 24 recursos no assembly. Omitir --check para regenerar. Cores de cenário das linhas 2 e 3 do MD remapeadas por proximidade e contraste para os índices das linhas 0 e 1 do port. Pode haver fusão de tons. Preserva índices zero, preto, branco, linhas 2 e 3 do port e efeitos dinâmicos. HUD compartilhado com cenário pode mudar de tom. Sem alterações nos packs PCE, tiles, mapas, SAT ou VRAM. Cidade inicial city.c já usa dados do Genesis. Costa, cachoeira, cemitério e deserto continuam com os dados do PCE. Sem substituição das paletas especiais de chefes ou de cinema.
- pwsh -File build/all251.ps1 recompila as duas regiões e roda motion, forest, return. Demais comandos por região V=NTSC ou PAL, com PYTHONPATH apontando para build/dep251 (lz4). pwsh -File build/maps251.ps1 V castle,stage4,stage5,keep,hud,full e build/range251.ps1 V range e build/dual251.ps1 V dual. python build/city251.py V verificou a entrada direta em STG1A, sem validar a travessia completa da cidade. python tools/test_stage_palette.py 8/8. python build/iso251.py verificou os 24 recursos nas duas ISOs, 55 arquivos por CUE, trajetórias e picos. dist preservado inclusive alterações prévias.
- Genesis Plus GX, 2156 amostras NTSC e 1804 PAL sem divergência em dx, dy, pose, HP ou flash. motion/motion.csv sem cabeçalho, colunas nível, registro, passo, cinco campos GX, cinco PCE, quadro, cores. Pico motion 44 em 6796/6795, 6 sprites e 136 pixels por linha. Borda 7 sprites e 208 pixels. Floresta 45 em 3757 e volta 45 em 4365, castelo 40, ato 4 46, ato 5 39, cidade 45, costa 56 em 3467 NTSC e 5145 PAL. Imagens motion/l2-r12-31.png, motion/l2-r24-28.png.
- build/stg1a-rooftops-20261212/t251-{NTSC,PAL}/valis3.cue usa as faixas locais de dist. ISO SHA-256 NTSC d4b2844733c22c5b8020844fd6995cba66f8cbadd30f0ce64cfa83c11b35e8ef e PAL 355df2df5a0b056a817d6075cf4d08bde9de019dc26954b99e4af423e5ca6a96. Contexto abaixo de 60%.

### T252 — contraste das fases em comum com a ROM USA

- Versão final t252b. A primeira tentativa t252 podia reduzir a contagem de tons da cidade por considerar preto e branco ausentes como ocupados. Descartada. tools/pack_md_backgrounds.py agora pontua a distância de cor, as fusões e as inversões de luminosidade das entradas realmente usadas na paleta. Aceita a troca apenas quando há ganho de tons distintos na linha, com limite de desvio. Mantém a origem do T251, transparências, extremos preto/branco, linhas 2 e 3 do port e índices dos tiles. Nenhuma troca de tiles ou de personagens.
- python tools/pack_md_backgrounds.py "Valis III (USA)/Valis III (USA).md" --report build/md252.csv --contrast build/contrast252.csv --check. Sem --check regenera assembly. Das 48 linhas em 24 recursos, 17 recursos recuperaram tons. As fusões somadas por linha passaram de 64 para 25. Floresta 5→1, lago 2→0, fortaleza keep0/1/2 12→3, castelo 9→0. As cavernas e gallery1 estavam sem perdas. Comparação binária nas duas ISOs com os mesmos arquivos do T251 para phase4a0/1, phase4b0/1/2, stage2_state_pal e stage2a2_state_pal. Costa, cachoeira, cemitério e deserto preservados.
- python tools/compare_md_backgrounds.py usa a ROM capturada em build/gx251, quadro 2500, e o mesmo quadro de cada versão do port. build/compare252-NTSC.png e build/compare252-PAL.png contêm 13 comparações por região. A ROM é referência visual de cenário, sem exigir enquadramento igual, especialmente na muralha e prova. build/edges252.csv mede pares vizinhos horizontais e verticais que mudam de cor idêntica para distinta ou vice-versa entre T251 e T252. Saldo +3719 NTSC e +3322 PAL. Na floresta PAL houve 93 ganhos e 9 perdas locais, saldo +84. Métrica de separação de pixels, sem medir a intensidade perceptual do contraste. Sete quadros por região ficaram com saldo zero. A cidade foi amostrada na entrada, sem travessia completa.
- pwsh -File build/all252b.ps1, python build/iso252b.py e python tools/test_stage_palette.py. Genesis Plus GX, 11 testes por região e captura direta da cidade, 8 testes de paleta. motion 2156/1804 amostras sem divergências, 46 cores, 6 sprites/136 pixels por linha. range 7/208. Pico de cores visíveis em NTSC e PAL 56 na costa (3467 e 5145), floresta 47 (3757, volta 4365), cidade 45, castelo 43, ato 4 46, ato 5 39. As duas ISOs contêm os 24 recursos esperados. 55 referências por CUE. dist preservado.
- build/stg1a-rooftops-20261212/t252b-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC 366aef3628e0d74033b18131ae689d5f1fcb463f6df5df5670170a51fd9919d6 e PAL f534d2ac1ee73a188ec80a478707d9e58a069bcb2b69db92d0fffab18d6c6572.

### T253 — revisão individual das 25 fusões restantes

- Versão final t253b. A primeira tentativa t253 deslocava uma rampa inteira de verdes e repetia cores entre linhas na muralha. No quadro 10560 sumiam 778 fronteiras entre pixels em NTSC e 628 em PAL. A versão final mantém os verdes baixos e leva o verde 0A0 da base para 0C4 da própria muralha ($226E). O quadro NTSC ganhou 243 fronteiras sem perder nenhuma.
- tools/pack_md_backgrounds.py, SHADES. Correções pontuais em 13 linhas, 11 recursos. Cidade 17 fusões contando variantes de entrada, queda e telhado, floresta 1, muralha 3, prova 3, galeria final 1. Cada substituição verificada em palavras CRAM não transparentes do cartucho USA indicado no T251. Foram usadas também a linha comum $31DE, tons da mesma fase em outra sala e cores das linhas de atores como referência. Apenas índices de cenário foram alterados. A mesma cor pode ocorrer em linhas distintas. Base PCE significa o pacote convertido antes da adaptação ao cartucho.
- python tools/pack_md_backgrounds.py "Valis III (USA)/Valis III (USA).md" --report build/md253.csv --contrast build/contrast253.csv --check. Remover --check para gerar novamente. tools/audit_md_shades.py com o mesmo cartucho confere os pares em T252b e T253b, NTSC e PAL. build/pairs253.png e build/pairs253.csv, 25→0 fusões dentro de cada linha. A auditoria confirma ainda os mesmos blocos phase4a0/1, phase4b0/1/2 e paletas stage2_state_pal e stage2a2_state_pal nos quatro discos. Exclusivas preservadas.
- pwsh -File build/all253b.ps1, python build/iso253b.py e python tools/test_stage_palette.py. 22 testes do Genesis Plus GX e 8 de paleta passaram. 2156 amostras NTSC e 1804 PAL de movimento sem divergências, 47 cores e 6 sprites/136 pixels por linha. Borda 7/208. Floresta 48 em 3757, volta 48 em 4365. Pico geral 56 em 3467 NTSC e 5145 PAL. Cidade até o telhado com python build/route253.py V R para V NTSC/PAL e R 252b/253b. Pico T253b 47 NTSC e 49 PAL.
- python tools/compare_md_backgrounds.py --revision 253 produz build/compare253-NTSC.png e build/compare253-PAL.png, 16 cenas por região com a referência MD do T251 e dois quadros equivalentes do port. A referência visual não pressupõe geometria ou momento idênticos. build/edges253.csv. python build/details253.py mede outra amostra de 114 PNGs pareados em build/details253.csv. 10748 pares vizinhos recuperaram distinção, nenhum perdeu nessa amostra. A métrica conta diferenças de RGB, sem garantir intensidade perceptual ou cobrir cada quadro da campanha.
- build/stg1a-rooftops-20261212/t253b-{NTSC,PAL}/valis3.cue com 55 referências válidas cada, 24 recursos conferidos por ISO e dist preservado. SHA-256 ISO NTSC ff6d0830f90d0f7e90e31ea73e0e8448e24e83e354569b2060b648a61506e71c e PAL 902191c4b2ce6709343701f5bb935bd6e18ffb327a3cf6bb76b06f7a1cd61ab7.

### T254 — transferência aos 60,13%, antes das alterações de jogo

- Pedido “Bora pro T254 então, compara lado a lado as paletas dos personagens, inimigos e chefes com a ROM do Mega Drive, ajusta onde der e mantém os exclusivos do PCE. Testa em PAL e NTSC respeitando as 61 cores.” Único escritor sucessor. Checkout com mudanças prévias sem commit. dist e T253b preservados, sem processos ativos.
- ROM USA fornecida no T251. python build/look254.py mostra paletas RAM $FFD700 e $FFD720 em GX e linhas PCE do port. Linha 0 comum $31DE, linha 1 do descritor T251. game/src/stage2b_state.c e keep.c usam linhas 2 e 3 para inimigos e herói. gallery.c:301 troca a linha 2 pela paleta do glames.bin no duelo e por branco no flash. Preservar efeitos e HUD. Confirmar as equivalências por ator, não trocar cegamente linhas inteiras. As entradas e ponteiros dos cenários constam em tools/pack_md_backgrounds.py.
- Capturas novas do cartucho em build/gx254, fight254 e skip254, cópias locais temporárias usando build/md251.py e scripts homônimos .py. build/actors254.png resume gx254 (ordem em grid254.py). build/boss254.png e skip254.png linhas de salas 5,6,12,15,20,24,25,27 e colunas quadros 1600..4600 passo 600. skip254 avança diálogos com Start, mostra lago com inimigo, sala 15 e floresta. Alguns chefes ainda só em diálogo ou saída para cidade. Usar frame_2200.png etc e ram_2200.bin na pasta numerada. Tentar Start só até quadro 2500, ou movimento a partir da primeira sala na mesma fase para evitar retorno ao índice 0. Não afirmar cores de combate sem evidência. Nenhum ajuste T254 ainda. Próximo passo comparar amostras e implementar overlays de atores preservando índices, transparência e cenas exclusivas do PCE. Adaptar build/all253b.ps1 e dependências com novo destino t254 e incluir quaisquer novos arquivos no Docker. Atualizar auditoria para comparar apenas linhas de cenário preservadas e novas de atores. Entregar PNGs lado a lado, CUE, métricas e checkpoint.

### T254 — paletas dos atores e duelo final

- ROM USA e descritores do T251, capturas locais da transferência acima. python tools/pack_md_backgrounds.py "Valis III (USA)/Valis III (USA).md" --report build/md254.csv --check (retirar --check para gerar). HERO usa tons de $31DE para pele, cabelo e dourados nas linhas compatíveis, incluindo variantes Cham e Valna. FOES troca índices pontuais de floresta, lago, keep0/1, castle0 e phase4c0 por cores da linha 1 das salas. Correspondência visual por tom e função da linha, sem identificação individual de cada inimigo. Glames usa os 15 tons opacos de $2F0C da sala 24. A paleta do chefe do telhado já coincide nas 15 entradas com $1C10. Ashura usa linha 2 de phase4c2, mantida. Sem confirmação de todas as paletas dinâmicas dos chefes no cartucho. As capturas MD são referências de sala, inclusive diálogo ou sala sem chefe. Sem troca dos tiles, índices, SAT, DMA ou rotina de flash.
- python tools/audit_md_actors.py "Valis III (USA)/Valis III (USA).md" confere as quatro ISOs T253b/T254, 24 pacotes, Cham, Valna, Glames e chefe do telhado. build/palettes254.png e build/actors254.csv. 206 entradas alteradas em 31 das 52 linhas contando variantes. Nenhuma redução de tons distintos por linha. Mantidos phase4a0/1, phase4b0/1/2, stage2_state_pal e stage2a2_state_pal. dist preservado.
- pwsh -File build/all254.ps1 e python tools/test_stage_palette.py. 22 testes GX aprovados após atualizar a expectativa RGB565 do cabelo de Yuko de 0239 para 033D em tools/test_forest_hud.py e repetir pwsh -File build/maps254.ps1 V hud para NTSC/PAL (o log inicial contém as duas falhas, hud.log por região já atualizado). 8/8 paleta. Movimento 2156/1804 amostras sem divergências, 48 cores em 6796/6795, linha 6 sprites/136 pixels, range 7/208. Floresta 50 em 3757 e retorno 50 em 4365. Castelo 46 em 3217/3312, ato 4 46 em 8707, ato 5 com feitiços 41 em 9363/9287. Pico geral 56 de 61 na costa em 3467 NTSC e 5145 PAL.
- Último ajuste restrito à cidade. Mantido 088 em room3, type2 e lit para recuperar seis fronteiras amarelas em 8399. Recompilado com pwsh -File build/t254.ps1 V e repetidos python build/route253.py V 254 e python build/city254.py V nas duas regiões, pico 47 NTSC e 49 PAL até telhado. Demais rotas medidas antes desse ajuste. python build/compare254.py gera build/compare254-NTSC.png e build/compare254-PAL.png, 19 cenas cada. build/edges254.csv sem perdas de fronteiras RGB nessas amostras. Cidade NTSC alinhada pelo menor número de pixels diferentes em ±5 quadros, 2650 contra 2652. Métrica não garante contraste perceptual.
- python build/iso254.py, 55 referências por CUE. build/stg1a-rooftops-20261212/t254-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC 840601fdcc076cb26f1d6189594707b386f33395f985518624f378a7998bea31 e PAL 1a43a198482806df25a7f809c9c9071af390a10ec4d5f8bd4b843518e022c2ef. Contexto abaixo de 60%.

### T255 — chefes em combate e paletas de dano

- ROM USA do T251 fornecida pelo usuário. python tools/capture_md_bosses.py "Valis III (USA)/Valis III (USA).md" verifica SHA-256 e roda a ROM no Genesis Plus GX 1.7.6 NTSC em cópias temporárias. A seleção inicial em $56A preenche $FFF414 e pula a introdução até $58E. A sala 6 começa na entrada original. As salas 25, 26, 28, 29 e 24 usam ajustes de posição inicial ou rolagem no descritor para atingir o chefe. Controles para diálogo e luta, sem alterar HP, IA, sprites ou paletas do cartucho. Trechos controlados, não uma campanha contínua. Saída build/md255/combat/<sala>/{combat.csv,quadro.bin,quadro.png}. O Windows bloqueou as subpastas temporárias na primeira tentativa, a execução local autorizada passou.
- Evidência no 68000. $89D2 percorre 16 slots em $FFE15A com passo $CE. ID +$0C, HP +$0E, contador de dano +$2C. $8CDC escolhe A1/A2 e transfere 16 palavras a $FFD720. As chamadas em $A526, $BB38, $D3E2, $123B4, $10044, $13BBC usam respectivamente os seis pares abaixo. Confirmados nos estados pós-quadro GX, CRAM offset $22425, formato compacto de 9 bits. Em todos os seis casos a CRAM de dano aparece de N+2 a N+7 e volta em N+8. N é o primeiro decréscimo de HP do chefe.
- Telhado sala 25 ID $14 slot 2, N 1320 HP 180→172, $B510/$B530. Lago 6 ID $1F slot 1, N 6063 HP 180→172, $C628/$C648. Muralha 26 ID $2C slot 0, N 1334 HP 240→230, $226E/$E222. Zalude 28 ID $5C slot 0, N 858 HP 1000→990, $6988/$12E08. Ashura 29 ID $51 slot 0, N 1438 HP 550→540, $6716/$11168. Glames 24 ID $67 slot 0, N 1030 HP 120→110, $14FDE/$14FFE. A paleta normal de Glames é também carregada de $6A5C ao entrar no duelo. A referência $2F0C do T254 era da galeria. No port, o chefe do telhado usa linha 1, corrigindo o rótulo 2 no quadro de paletas histórico T254.
- python tools/pack_md_backgrounds.py "Valis III (USA)/Valis III (USA).md" --report build/md255.csv --check. Sem --check gera game/src/md_boss_colors.h e o bloco de Glames em gallery_res.s. tools/audit_md_actors.py segue consultando a versão de entrada do T254. game/src/boss_flash.h mantém o índice zero, escreve 15 cores e conta por VBlank. O dano começa em N+2 e dura 6 quadros NTSC ou 5 PAL (~100 ms). stage1a_roof.h substitui branco por azul acinzentado, stage4a_capture.c e iceboss.h trocam ocultação por tons vermelhos apenas em Ashura, gallery.c usa dourado em Glames. Projéteis que compartilham a linha também mudam. Sem alterações na lógica de ataque, invulnerabilidade, mapas, tiles ou capacidade de VRAM. Chefes da muralha e lago e Zalude sem equivalente visual confirmado nesses encontros do port, apenas referência.
- Docker local valis-t223, pwsh -File build/t255.ps1 V para NTSC e PAL, pwsh -File build/tests255.ps1, python build/iso255.py. Todos os 22 testes GX passaram em build/all255.log e python tools/test_stage_palette.py passou 8/8 após repetir fora da restrição de diretórios temporários. 2156/1804 amostras de movimento sem divergência. Pico geral 56 cores em 3467 NTSC e 5145 PAL. Floresta 50 em 3757, volta 50 em 4365, castelo 46 em 3217/3312, ato 4 46 em 8707, ato 5 43 em 9366/9290. Borda 7 sprites/208 pixels por linha. Avisos antigos de conversão em stage_pickups.h permanecem.
- Capturas do port por controle para R 254 e 255. pwsh -File build/port255/run.ps1 tR, python build/roof255/keep.py V R, python build/roof255/run.py V R, python build/roof255/run.py PAL R D para atrasos D=1..5, python build/roof255/audit.py R. T254 PAL delay4 deixava o telhado em branco até o fim da amostra no quadro 6952 mesmo com hit=0. T255 PAL todos os seis alinhamentos retornam ao normal. N NTSC/PAL sem atraso no telhado 7846/6923, Ashura 18761/18761, Glames 9045/8969. Entre os instantâneos T255 dos duelos até 12 sprites e 176 pixels por linha, máximos independentes, sem estouro nos estados verificados. Não cobre todas as combinações de projéteis ou golpes fatais.
- python tools/audit_md_bosses.py "Valis III (USA)/Valis III (USA).md" compara a CRAM de combate com a ROM e gera build/boss255.csv (514 registros), build/boss255-MD.png, build/boss255-{NTSC,PAL}.png e build/preserved255-{NTSC,PAL}.png. Pico de 52 nas amostras MD e 42 no port T255 nas janelas de impacto. Fortaleza STG2C e prova com as mesmas paletas e 64 PNGs idênticos ao T254. Verificados os oito pacotes exclusivos ou preservados em ambas as versões e regiões.
- build/stg1a-rooftops-20261212/t255-{NTSC,PAL}/valis3.cue usa faixas de dist, 55 referências válidas em cada CUE. SHA-256 ISO NTSC 5fbb4325635ae4957234d94f27fed79c30853143c27a6cd3b55b361c70ccf28e e PAL 9352d5754bb245b7e74e1e156aecd65f5568a0be6581a9373bcae5173a4aef12. dist e builds anteriores preservados. Sem commit.

### T256 — início e transferência pela regra de 60%

- Pedido “Bora pro T256 então, compara lado a lado as paletas das magias, projéteis e efeitos de ataque com a ROM do Mega Drive, ajusta onde der e mantém os exclusivos do PCE. Testa em PAL e NTSC respeitando as 61 cores.” Sem alterações no jogo T256 nem processos ativos. Checkout com todo o trabalho anterior sem commit, preservar dist e builds anteriores.
- Ponto de partida game/src/glames.h:80, pose <14 linha 2, pose 16 linha 1, demais linha 3. game/src/stage1a_magic.h:52–75, res_roof_spells e res_party_spells. Examinar também stage2_wave.h, campaign_items.h e stage_combat.h. Próximo passo instrumentar cópia de tools/capture_md_bosses.py para capturar disparos e magias pelo SAT e CRAM, usando build/match255.py para decodificar sprites nos estados GX e build/code255.txt para consultar o 68000. Testes e comandos acima. Docker pode exigir execução autorizada fora da restrição local.

### T256 — projéteis, magias e efeitos no telhado

- ROM USA fornecida SHA-256 6404ca8b868d3eaa8939a53ffc8a14e2c53dabdbf80fafcb23f99b5f3beca52a. Com PYTHONPATH=tools;build/dep251 executar python build/md256.py "Valis III (USA)/Valis III (USA).md" e python build/magic256.py com o mesmo argumento. Cópias temporárias e entrada da sala 25 como T255. Genesis Plus GX 1.7.6 NTSC. No segundo ensaio MP 12 em $FFF44A e seleção 1..3 em $FFF452 no quadro 1180, cima e ataque em 1200. Evidência 68000 $6E6E, $7078 e $79AC. Sem escrita de paletas pelo teste.
- Orbe MD quadro 1280 tiles 1225/1229 linha 1. tools/pack_stg1a_rooftops.py e game/res/gfx/stage1a_roof_tiles.bin ajustam apenas os 512 bytes a partir de 618*32 do orbe PCE SAT 4896, VRAM tile 772. Oito cores passam às cinco do MD 000/644/666/AAA/EEE. Mantidos contorno, transparência, SAT, CRAM e flash do T255. Onda MD 1216 tiles 436..447 com 048/068/0AA/0EE/EEE, port preserva 048/088/0EE. Fogo MD 1256 tile 464, faíscas 1284. Mantidas as magias PCE sem equivalência exata de cores na linha 3 compartilhada. Bancos roof_spells, party_spells e roof_bursts idênticos nas quatro ISOs. Magias 2 e 3 de Yuko MD ao lado de Cham e Valna são referências visuais, não identificação de equivalência.
- pwsh -File build/all256.ps1, build/all256.log 22/22 GX, python tools/test_stage_palette.py 8/8, python build/iso256.py 55 referências por CUE. Movimento 2156/1804 sem divergência. Pico 56/61 na costa quadros 3467 NTSC e 5145 PAL. build/stg1a-rooftops-20261212/t256-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC b6ab9820235e2a6239e476657f3f5b3538933fe229595535df75d10e4a9b7dc6 e PAL b6729572667916d3afb40c3b1a1c9be63e78e41edc7f01998492613066e4ffb6.
- python build/roof256/run.py V 256 por controle, primeiro dano 7846/6923. Para R=255,256 e V=NTSC,PAL executar python build/roof256/cast.py V R e python build/roof256/party.py V R H com H=1,2. Ensaios controlados com MP, item e personagem em RAM. python build/audit256.py gera build/attack256-{NTSC,PAL}.png, build/attack256.csv e build/frames256.csv. Nos 115/101 estados T256 auditados picos 42 em 7848 e 37 em 6953, até 9 sprites e 240 pixels por linha. Não cobre todos os ataques da campanha. dist e T255 preservados. Sem commit.

### T257 — ondas, magias e ataques nos atos seguintes

- ROM USA do T256, cópias temporárias em build/md257. PYTHONPATH=tools;build/dep251, python build/md257.py "Valis III (USA)/Valis III (USA).md" para 16 salas, repetir com argumento final 3 e 4. Genesis Plus GX NTSC. Seleção inicial do T255, MP 12 e $F452=1+sala%3 no quadro 890, cima e ataque em 900. Salas 3 e 4 mostram cidade. Para costa e cachoeira PCE a referência é apenas a onda da sala 4. Sem atribuir equivalência a cenários ou personagens por semelhança.
- Mesmo material PCE do T243, STG2A TJCD0009 faixa 02 setor 344, estado Beetle build/probe233b/s0045.bin, MPR ff f8 80 81 82 85 83 00, SAT 864/872 paleta 6. python tools/pack_stage2_wave.py build/probe233b/s0045.bin game/src/stage2_wave.h. O índice 1 da onda agora usa branco EEE na posição 15 da linha 3, mantendo 13/12/11 para o restante. VRAM 976..987. MD SAT 436/440/444 quadro 766 usa 048/068/0AA/0EE/EEE. Costa e cachoeira 044/088/0CC/EEE e floresta 048/0AA/0EE/EEE. T256 contra T257 na costa e floresta, 42 pixels diferentes em cada recorte, SAT e CRAM iguais. Sem alteração das centelhas, ícones de magia, projéteis dos chefes e efeitos exclusivos. A magia fora do telhado pode mostrar um ícone de 8x8 no port. Comparação por família, sem converter esse ícone em ataque do cartucho.
- Build pwsh -File build/t257.ps1 V para V NTSC e PAL usando Docker local, pwsh -File build/tests257.ps1 com build/tap257.py. build/all257.log 24/24 GX. python tools/test_stage_palette.py 8/8. python tools/test_stage2_wave_pixels.py build/probe233b/s0045.bin build/stg1a-rooftops-20261212/t257-V com --pal para PAL, 229 pixels conferidos nas duas direções e regiões. Movimento 2156/1804, floresta 50 em 3757 e volta 50 em 4365. Máximo 56/61 na costa em 3467 NTSC e 5145 PAL.
- Capturas de controle e ensaios a partir de estados GX, com item e MP definidos em RAM. python build/cast257.py V front keep stage4, python build/cast257.py V back castle stage5 full, python build/cast257.py PAL party keep, python build/shot257.py V shot full keep castle stage4 stage5. python build/audit257.py produz build/attack257.csv e build/{attack,magic}257-{NTSC,PAL}.png. Nos estados do port auditados, NTSC 36 amostras, 49 cores, 13 sprites e 208 pixels por linha. PAL 40 amostras, 54 cores, 12 sprites e 208 pixels. Máximos independentes. Ashura quadro 18720 e Glames 8960. Amostragem sem cobertura exaustiva de ataques. pwsh -File build/base257.ps1 V power,hud e python build/zoom257.py geram build/wave257-{NTSC,PAL}.png.
- python build/iso257.py, 55 arquivos válidos por CUE. build/stg1a-rooftops-20261212/t257-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC 8a0a9dd2b72c90a923cdf4fc219dfd11db405d6e11efed0ef521d377289049e1 e PAL db4d584319d7364e6eb8aba0a9daa8179c84ebf75a532e66c63d93165b188b92. dist e T256 preservados. Sem commit.

### T258 — itens, power-ups e ícones de magia

- ROM USA T256, python build/md258.py "Valis III (USA)/Valis III (USA).md" com PYTHONPATH=tools;build/dep251. Cópias temporárias GX NTSC em 22 salas. Posições e IDs controlados nos slots $FFF23A, magia equipada $FFF452. Rotinas $8262, $82DA, $844A, tabela $852C. Tiles 1960/1956 HP, 1940/1936 MP, 1948/1952 espadas, 1944 vida, 1920 estrela e 1924/28/32 magias. HUD $B08 tabela $C58, VRAM $D826. Painéis distinguem banco residente de aparição natural. Descartados quadros MD de injeção acima do limite de linha, incluindo sala 29 quadro 1001.
- game/src/city_items_res.s mantém máscaras 8x8, caixa, brilho e meia célula. tools/pack_stg1a_rooftops.py roof_pickups reaproveita boss1/live.bin 4000, padrões PCE existentes. game/res/gfx/stage1a_roof_spells.bin muda só primeiros 1280 bytes. stage1a_magic.h usa linha 3 também para MP, recupera detalhes da gema. Vermelho aproximado. Gelo e trovão fora da tabela de prêmios do telhado.
- pwsh -File build/t258.ps1 V e build/run258.ps1, build/all258.log 24/24 GX, test_stage_palette 8/8. python build/iso258.py 55 referências, 56/61 na costa 3467 NTSC e 5145 PAL. build/stg1a-rooftops-20261212/t258-{NTSC,PAL}/valis3.cue. ISO SHA256 NTSC f065db58ae8d2b3210aa6aa6ec6af7dd5e9ad9e35a39f18731f3ccc642715220 e PAL a37233a0830bd419527a0999fc25ed076311fa4fe58bb0463fd410728b42c908.
- python build/roof258/open.py V R para 257 e 258 força primeira estrela aberta e alterna recompensas. python build/trial258.py V e python build/audit258.py geram build/items258.csv e build/{items,phases}258-{NTSC,PAL}.png. 27 bancos por região mais oito recompensas. Amostras T258 51/50 cores, 7 sprites e 176/160 pixels por linha. Fortaleza II normal NTSC e Cham PAL, lago normal nas duas, variante Cham 38 só inspecionada em lake_res.s. dist e T257 preservados. Sem commit.

### T259 — transferência aos 60,12%

- Pedido integral “Bora pro T259 então, abre uma nova conversa pela regra dos 60% e compara lado a lado as paletas do HUD com a ROM do Mega Drive em todas as fases, ajusta onde der e mantém os exclusivos do PCE. Testa em PAL e NTSC respeitando as 61 cores.” T258 concluído, checkout com alterações anteriores sem commit, sem processos de escrita ativos, nenhuma mudança no jogo para T259. Próximo passo comparar HUD nos estados build/md258, build/port258, build/city258 e build/roof258, com build/data258.py e build/audit258.py. Preservar dist e anteriores.

### T259 — HUD comparado com o cartucho, PAL e NTSC

- ROM USA fornecida, SHA-256 6404ca8b868d3eaa8939a53ffc8a14e2c53dabdbf80fafcb23f99b5f3beca52a. Reuso dos estados GX NTSC build/md258 em 22 salas. Window $D800, H tile 1506 linha 0 índices 8/3/1, CRAM 0AA/ACE/EEE. build/hud259-MD.png. A sala MD é referência cromática, inclusive nas áreas sem equivalente direto. Nenhuma nova extração do CD.
- python tools/pack_hud_ink.py gera game/src/hud_ink.h e game/res/gfx/hud_ink.bin. Reindexação do texto HP, MP, TIME, P e dígitos PCE na linha 3. Cidade e floresta 0AA/ACE/EEE, telhado 088/ACE/EEE, costa e cachoeira 088/8AE/EEE. H40 usa 1452..1468 dos 20 tiles reservados. H32 de roteiro, barras, espadas, retratos, corações e exclusivos mantidos. Na costa/cachoeira os tiles de texto 2,3,13,28..32,38 usam E preto opaco. Na floresta mantidos 864..902 e dígitos 905..914. A tentativa de reescrever os tiles durante o carregamento falhou no teste de plantas. A versão final substitui dados nas mesmas posições antes da montagem e passou sem mudar as asserções.
- pwsh -File build/t259.ps1 V para NTSC e PAL, pwsh -File build/final259.ps1, build/all259.log 24/24 Genesis Plus GX, python tools/test_stage_palette.py 8/8. python build/iso259.py verifica 55 referências de cada CUE. Costa 56/61 quadro 3467 nas duas regiões. Telhado com recompensas forçadas e dano no chefe 42 em 7819 NTSC e 38 em 6916 PAL. Sem varredura exaustiva de combinações.
- Com PYTHONPATH=build/dep251, python build/trial259.py V e pwsh -File build/resume259.ps1 V R e build/extra259.ps1 V R para R 258 e 259. Lago com Cham após restaurar, quadro 5200. Fortaleza II nas duas composições nas duas regiões. Com Cham NTSC o roteiro adicional de 16000 quadros termina no filme 45 nas duas versões. Estendido a 19000, chega ao castelo em 16399 nas duas. python build/audit259.py e python build/compact259.py. build/hud259.csv e build/hud259-{NTSC,PAL}-{1,2}.png. 32 recortes por região incluindo encontro e descida. CRAM idêntica entre versões nos 64 pares. Nos cinco HUDs ajustados diferenças só dentro do texto e máscaras iguais. Nos demais recortes o cenário do castelo I/II varia, com corações idênticos. Estrada NTSC usa 8960, em 9000 o diálogo já saiu na T259. Pequenas diferenças de sincronização, inclusive primeira recompensa do telhado NTSC um quadro depois. Picos nas amostras NTSC 51 cores (5600), 11 sprites e 224 pixels por linha. PAL 50 (5520), 9 e 192. Máximos independentes.
- build/stg1a-rooftops-20261212/t259-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC b4b4f882767d12ebef88829db34b09f56a3c52a67ad2a52cf908d9e0d52ef082 e PAL 82f03c8a352d176510dae4729521bc9c8aba3d69bab7e57946895bd593c3f558. dist e T258 preservados, sem commit. Contexto abaixo de 60%.

### T260 — barras e retratos, versão final t260b

- Comparação solicitada com a ROM USA da T259. Mesmos estados GX md258, 22 salas NTSC. Window $D800 HP 1478 (E60/CC6/EEE), MP 1483 (460), lâmina 1460/61 e ponta 1476/77. Retratos da sala 13 quadro 1001. Reutilizados os recursos PCE do projeto, sem nova extração. As salas de referência não implicam correspondência integral de fase.
- python tools/pack_hud_ink.py gera game/src/hud_ink.h e game/res/gfx/hud_ink.bin (6368 bytes). As primeiras compilações t260 foram substituídas por t260b após revisão do cabelo e das sombras de rosto. Barras H40 nos tiles 1469/1470 da reserva de relógio. Cidade, telhado e floresta reproduzem as quatro cores HP/MP da ROM, costa e cachoeira usam C40/AA4/EEE e 440. Lâmina na linha 2 na costa, cachoeira e floresta, preenchimento e contorno na linha 3 no telhado. Aproximações com cores disponíveis. Carga, poses, personagens, magia, contagem e limites preservados. Paletas dos retratos ajustadas na cidade, costa, cachoeira e floresta. Dois pixels pretos opacos do rosto na cidade ficam em 202. Sem alterar transparência. Preservados o trio nativo do telhado, o encontro e a descida de roteiro e as fases com corações ou sem painel completo.
- pwsh -File build/t260b.ps1 V (NTSC e PAL), pwsh -File build/final260b.ps1, build/all260b.log. Genesis Plus GX, 24/24 rotas principais mais 4/4 de retomada com Cham e composição alternativa da fortaleza. python tools/test_hud_ink.py 4/4 e python tools/test_stage_palette.py 8/8. python build/iso260b.py confere as 55 referências de cada CUE. Costa 50/61 no quadro 3467 nas duas regiões, contra 56 na T259. Telhado com dano no chefe, picos 41 em 7818 NTSC e 37 em 6916 PAL. Máximos das amostras dos painéis 46 cores, 11 sprites e 224 pixels por linha NTSC e 45, 9 e 192 PAL, máximos independentes. Cobertura por rotas e amostras.
- python build/audit260b.py e python build/compact260b.py. build/hud260b.csv e parts260b.csv, hud260b-MD.png, hud260b-V-{1,2}.png e zoom260b-V.png. 32 pares T259/T260 por região com CRAM igual. Grutas I NTSC usa 24400/24360 para evitar o fade. Castelo I/II tem diferenças de cenário na faixa, corações idênticos. Nas cinco áreas ajustadas diferenças limitadas às barras, espada e retratos no recorte.
- PYTHONPATH=build/dep251, python build/party260.py V R e python build/gauge260.py V R (R 259 e 260b). python build/group260.py e python build/mp260.py produzem party260-V.png e mp260-V.png. Retomada do estado controlado de recompensa 0 do telhado e A+C três vezes. Tiles 1249..1252 idênticos entre versões, retorno a Yuko. MP em RAM 24/9/0, 504/210/0 pixels na costa e cachoeira e 504/189/0 na floresta, arredondamento pré-existente.
- Abrir build/stg1a-rooftops-20261212/t260b-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC 161aa37ed57a55676dfba2ee347ae46a2a6bf8744fa2666af119a1f58ff236a9 e PAL 672dd28ecdb18aa259b632b78aeba4cde0a93fa9b82233c0d87d16545d248306. dist e T259 preservados, sem commit. Contexto inferior a 60%.

### T261 — transferência solicitada pelo usuário
- T260 final t260b verificada. Checkout com alterações anteriores sem commit, sem escritores ativos. Nenhuma mudança T261 ainda. Comparar HUDs compactos e de roteiro com a ROM USA, começar por build/hud260b.csv, encontro, descida e indicadores compactos. Preservar exclusivos PCE, dist e T260. Testar PAL e NTSC com até 61 cores.

### T261 — HUD compacto e de roteiro, final t261d

- ROM USA da T259, SHA-256 verificado por build/data260b.py. Estados GX NTSC em build/md258, HP 1478, MP 1483. Referência cromática, sem equivalência integral de cenas. Sem nova extração do CD. python tools/pack_script_hud.py após o empacotamento nativo gera script_meeting, script_descent, script_windows e script_clock em game/res/gfx. A linha de relógio tardia passou a 0 na tabela gerada. Uma tentativa com código extra excedeu MODULE_ROM PAL em 200 bytes e foi descartada.
- Encontro q.3500, barras HP e MP idênticas ao cartucho no recorte 96×16, E60/CC6/EEE e 460. Descida q.5500, HP 820/ACE/EEE, MP nativo 080, texto e relógio 08C/ACE/EEE, preto opaco F. Preservada a primeira janela da descida. Diferenças 909 e 702 pixels contra T260b, máscaras iguais. Corações 8×8 na linha 3, slots 922 no castelo e 908 na estrada e prova com E60/CC6/EEE, 688 nas grutas, colunas e gelo com E60/CC4/EEE. Mesma silhueta e contagem. Cruzes compartilhadas com a cura, diálogos, chefe, exclusivos e cinco painéis completos mantidos.
- pwsh -File build/t261c.ps1 V e build/final261c.ps1, build/all261c.log 24/24 rotas e 4/4 extras GX. python build/iso261c.py. Pico 50/61 na costa q.3467 nas duas regiões. Último ajuste das sete linhas de HP com pwsh -File build/t261d.ps1 V, python build/compare261d.py verifica 55 referências por CUE e somente 16 bytes do encontro e 12 da descida mais datas ISO diferentes de t261c. Em t261d repetidos python build/city261d.py V 261d, python build/roof258/open.py V 261d e pwsh -File build/motion261d.ps1 V motion nas duas regiões, PYTHONPATH=build/dep251. Roteiro 46 em 5350 NTSC e 48 em 4869 PAL, telhado forçado 41 em 7818 e 37 em 6916. python build/verify261.py e testes test_script_hud, test_hud_ink, test_stage_palette 15/15. Amostras e rotas, sem varredura exaustiva.
- python build/audit261d.py e python build/zoom261.py geram build/hud261.csv, hud261-V-{1,2,3}.png, zoom261-V.png e roteiro261-V.png (nome do arquivo sem acento). 32 comparações por região, T260b × T261 com CRAM igual e zero diferenças fora das áreas esperadas na faixa. Capturas t261d na primeira fase e t261c nos módulos idênticos. Lago e estrada em jogo via focus261 e focus261c, diálogo do lago e chefe também em tela inteira. Picos dos 32 quadros NTSC 46 cores no 5600, 11 sprites e 224 pixels por linha, PAL 45 no 5520, 9 e 192. Máximos independentes.
- Abrir build/stg1a-rooftops-20261212/t261d-{NTSC,PAL}/valis3.cue. ISO SHA-256 NTSC 995a3b819176911ebe45b910bc74cd0b49e6777bd9dfad6773fb3f86d63e5060 e PAL 905969384628e626f84148c7ebe4b9b9be8e6897085b2df295729f725623f8a6. dist, versões anteriores e alterações locais preservadas, sem commit. Contexto abaixo de 60%.

### T262 — indicadores de chefes, versão final t262d

- ROM USA fornecida na T255, mesmo SHA-256 verificado por build/data260b.py. Reuso de build/md255/combat, salas 25, 6, 26, 28, 29, 24. Em N−1 a N+8 do primeiro dano não se identificou medidor de HP separado para o chefe no cartucho. A barra de HP do jogador e a espada são referências de contraste. Sem nova extração. Telhado e Prova preservados. Os HP de cada versão são independentes.
- Fortaleza mantém a janela e as 16 unidades. Tile 324 linha 2 em 02E/08E/EEE, vazio 325 e jogador 326 linha 3 E62/AA4/EEE. Corações do guardião e de Ashura no tile 959 linha 3 com tons quentes. Mantidos 688 do jogador, contagens e formas. Glames usa a estrela 973 sem alterar o item 971. Primeiro protótipo 959 colidia com o banco do chefe. Auditoria do t262b revelou também transbordamento da transferência de 128 KiB em T261d. T262c divide a transferência e T262d move a janela do duelo de $A000 para $D000, liberando os tiles 1280..1293. Nos estados do golpe os 512 tiles de Glames (816..959, 976..1343) agora são idênticos a game/res/gfx/glames.bin após o cabeçalho de 3110 bytes. As diferenças de imagem fora do HUD estão confinadas a sprites de Glames com dados corrigidos.
- pwsh -File build/t262d.ps1 V, V NTSC ou PAL. python build/iso262.py confere as 55 referências de cada CUE e os 52 arquivos do disco. Entre t262 e t262d só GALLERY.MMD mudou. Usados os resultados do t262 para os demais módulos e repetidos Glames e fase 5 em t262d. Para R 261d e 262, PYTHONPATH=build/dep251, pwsh -File build/port255/run.ps1 tR, python build/roof255/keep.py V R, python build/roof255/run.py V R e python build/guard262.py tR V guard. Final python build/port255/capture.py t262d V glames, pwsh -File build/maps262.ps1 V stage4,keep e pwsh -File build/maps262d.ps1 V stage5. Logs build/routes262.log e build/routes262d.log. Rotas 6/6 GX. Pico 46/61 nas rotas medidas, q.8707 fase 4 e 3304 fortaleza nas duas regiões. Fase 5 pico 41 em 9047 NTSC e 8971 PAL.
- python build/audit262.py, build/render262.py, build/peaks262.py. build/boss262.csv, boss262-MD.csv, boss262-MD.png, boss262-V.png e zoom262-V.png. 144 pares de quadros N−1..N+10 em seis encontros por região com CRAM, HP e contagens iguais. Picos independentes 41 cores (NTSC 7848, PAL 18760), 12 sprites e 176 pixels por linha. Guardião 120→114 ainda mostra dez corações. Na rota contínua há oito em 10960, depois 6/4/2/1/0 até 11160. Cobertura por amostras e rotas, sem varredura exaustiva.
- build/stg1a-rooftops-20261212/t262d-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC 84514efacfe84d25c6b559125f7e33f91c100aa3f30f998dc0d3a5352bf8ae35 e PAL 516ee0b059e9fecbb352219f46b3357152e5a0d6550b17b0e45c1e65d292936d. dist e T261d preservados, sem commit. Próxima etapa em conversa nova pela proximidade de 60%.

### T263 — ataques e projéteis dos chefes, versão final t263b

- Base t262d. ROM USA fornecida em Valis III (USA)/Valis III (USA).md, SHA-256 6404ca8b868d3eaa8939a53ffc8a14e2c53dabdbf80fafcb23f99b5f3beca52a. Genesis Plus GX 1.7.6 em NTSC. python -B build/t263/probe.py R para R 25, 6, 26, 28, 29, 24. Entradas em cópias temporárias e controles do T255, VRAM e CRAM iguais a build/md255/combat no primeiro dano das seis salas. Leitura pós-quadro dos 16 atores em $FFE15A, SAT, CRAM e cores visíveis em 7.860 quadros. Pico 52 na sala 29 q.1440. Soma de larguras na SAT acima da linha em 230 quadros do lago e 75 da muralha no cartucho, incluindo peças fora da tela. Não mede descarte efetivo. Trechos independentes.
- Reempacotamento das formas já extraídas de TJCD0009. build/extracted/tracks.json, Valis III (Japan).cue, faixa 2 MODE1/2352, INDEX 01 no setor 225, zero no split track_02.bin. Bytes 16..2063 de cada setor. RomProvenance, STG4B/4C/5A setores 584/624/664 relativos ao índice. Tabela de frames do estágio a $A7E4 no banco de estágio $85 em $A000, VDC alternativo dos packers existentes. Sem nova identificação por execução HuC6280. Hashes em build/t263/source.csv. Cópias anteriores dos três pacotes em build/t263/*-original.bin.
- O telhado já tinha os cinco tons da sala 25, tiles 1225/1229 do ataque $15, inclusive na sequência de cinco lâminas. Mantidos o orbe e a órbita do PCE. Fortaleza e Prova mantêm fogo e espada. Não se atribuiu equivalente à corrente, ao lago, à muralha ou ao segundo padrão $53 de Ashura sem evidência visual suficiente.
- Sala 29, $52, linha 3, tiles 1217 e 1209+1201. As quatro poses 82..85 de STG4C têm as mesmas máscaras, incluindo as duas rotações. tools/pack_iceboss.py, tools/pack_md_backgrounds.py, game/src/phase4c2.s e iceboss.h usam a linha 0 nos tiles 1340..1403 com ECA/EA8/C86 nos índices livres 10..12. O dano do chefe não avermelha os cristais. Sala 24, $6A arco, $68 esfera e $69 dardos, linha 1, tiles 1309, 1311, 1315, 1319 e 1323. tools/pack_glames.py e glames.h passam os tiles 1320..1343 para a linha 2 do chefe, com o dourado de dano. As poses 114..118 conservam os disparos do PCE. Os 512 tiles em VRAM, 816..959 e 976..1343, conferem nas amostras. Mantidas a divisão de DMA de 128 KiB e a janela em $D000.
- Evidência adicional após t263 motivou t263b. Guardião STG4B, sala 28 de Zalude. Máscaras das quatro fases do anel e duas invocações coincidem com $5E e $5D nos tiles 1268..1326 e 1260/1264. Comparação por peça, sem equiparar a luta inteira. tools/pack_phase4.py e iceboss.h usam a linha 0 para 1400..1463 e 448..455. Verificados os dois mapas antes de preencher as seis entradas 10..15, quatro verdes, cinza claro e branco. Preservados corpo, invocação ascendente e base do tiro baixo em 1464..1471 na linha 2. Cores normais divergentes no guardião de 2104 para 567 em 2243 pixels opacos, aproximações de 020/666/888 e dois pixels de realce. Em Ashura de 1104 para zero em 1352, Glames de 671 para zero em 721. Mesmos totais em ambas as regiões. Máscaras intactas. Sem mudança de IA, dano, trajetórias, volumes de colisão ou temporização.
- Reproduzir da raiz com Docker valis-t223 e valis-t223pal. pwsh -File build/t263/buildb.ps1 V para NTSC e PAL. python -B build/t263/disc.py valida 55 referências por CUE e 52 arquivos da ISO. Só os oito módulos compartilhados STAGE4 e GALLERY mudaram entre a base e a final. pwsh -File build/t263/run.ps1 R stage5,stage4,roof,keep,observe,castle para R t262d e t263b. Para a final foram feitas duas chamadas com stage4,stage5 e castle,observe,roof,keep. 12/12 rotas finais GX por controle. A Prova inclui ciclo da espada sem revidar e conclusão normal. Glames inclui três padrões e 17 sobreposições. Picos a partir de q.2450 de 46/61 NTSC (telhado 5350, castelo 3217, fase 4 8707) e 48/61 PAL (telhado 4855).
- python -B build/t263/audit.py, compare.py, render.py e report.py no mesmo diretório de scripts, executados da raiz. build/t263/index.html, attacks-V.png, preserved-V.png, tiles.png, cartridge.png, duels.csv, cart.csv, tiles.csv, routes.csv, disc.csv. Em 12.734 registros dos duelos, HP, relógio, pose e geometria da SAT iguais. 2.230 pares de PNGs, 526 com alterações, zero pixels diferentes fora dos retângulos dos projéteis. Máximos independentes em ambas as regiões nos duelos de 44 cores (guardião 10460, Ashura 18599), 54 entradas na SAT, 15 sprites e 240 pixels por linha (Glames NTSC 9160 e 9363, PAL 9084 e 9287). Sem estouro medido no port. Cobertura das rotas e amostras, sem teste exaustivo em hardware.
- build/stg1a-rooftops-20261212/t263b-{NTSC,PAL}/valis3.cue. SHA-256 das ISOs NTSC 7da400edc1a5b48bb00455fca7fb000c082b7ea43971a8c69fb9df1faca1671b e PAL 859db66d09591786123d886fd2d9e617a4dad2660f7b9b2651c79fac4a3f5867. Faixas de dist referenciadas, dist e builds anteriores preservados. Sem commit. T263 concluído.

### T264 — guardião de STG4B, final t264d

- Base t263b. ROM USA local com o mesmo SHA-256 de T263. Nova execução NTSC no Genesis Plus GX da sala 28 de Zalude com entrada controlada em cópia temporária. 530 quadros de 680 a 1209, traço e estados amostrados iguais aos de T263. Mesma origem PCE TJCD0009, faixa 2 MODE1/2352, INDEX 01 setor 225, zero no split, bytes 16..2063. RomProvenance STG4B setor 584 relativo ao índice (809 no disco), tabela $A7E4 no banco $85 em $A000 e banco gráfico alternativo já identificado. Sem nova extração HuC6280. Ver build/t264/source.csv.
- Mesmas máscaras dos ataques $5E e $5D. Na paleta normal, comparação com a VRAM e a CRAM da ROM no quadro 1000. Poses PCE 91..94 do anel e 99..100 das invocações, tiles MD 1268/1284/1297/1314 e 1260/1264, CD 1400/1416/1432/1448 e 448/452. Divergências 146/130/142/133/8/8 para 0 em todas, 567 para zero em 2.243 pixels opacos por região. 252 de 020, 96 de 666, 217 de 888 e 2 de EEE. Mantidos os 16 ajustes das invocações. As quatro poses têm 11/17/0/18 exceções localizadas nos índices PCE 8 e 13. A primeira tentativa deixava 2 pixels na quarta pose, corrigidos na coluna 27. As 19 amostras com paleta avermelhada da ROM ficam fora da igualdade. No port o chefe pisca e os ataques conservam a cor normal durante o dano.
- tools/pack_phase4.py, game/res/gfx/phase4b2.bin e game/src/sandguard.h. Nos 77.850 bytes existentes, cópias dos 12 tiles de céu em 384..395, mapa e paletas em 400..407. Ao travar a câmera, na segunda etapa da carga (q.10379), B colunas 80..111 linhas 9..11 passa à linha 1, índices 8..10 recebem 404/402/204. A areia opaca cobre a parte inferior de B. Linha 0 índices 6/8/9 recebem 666/888/020. Composição da arena idêntica nos 57.344 pixels. Mesmos 16 passos DMA, 24+496 tiles antes da SAT em $B800. Glames mantém os 512 tiles, divisão em $220000 e janela em $D000. Sem mudar IA, dano, colisões, movimento, invocações, corpo, HUD ou base vermelha 1464..1471 na linha 2.
- T264b mostrou 31 pixels na saída NTSC. T264c retirou a verificação da paleta do laço principal, mas no retorno da morte as cores voltavam antes do mapa. Na final game/src/stage4a_capture.c restaura os dois juntos no último quadro congelado, 10540. Morte em 10495 e retorno em 10541 com 24 HP. O tiro congelado usa os índices novos durante a restauração. Sem a faixa cinza. Em 4.072 pares de PNG da sala na rota normal, 1.325 mudaram, 71.728 pixels na máscara exata dos ataques e 3 fora, estes no apagamento NTSC q.11550 y34 x188..190. Nos dois testes extras de morte, 368 registros e 96 pares de PNG, 8 pixels de céu reaparecem antes em PAL q.10541 y39 x26..33. Cada resíduo dura um quadro. Sem outros desvios visíveis nas amostras. Não é equivalência da luta inteira.
- 12/12 rotas GX por controle. Pico da luta 47/61 em ambas q.10464, rotas desde q.2450 com máximo NTSC 47 e PAL 48 (telhado q.4855). 12.734 registros de duelos com HP, relógio, pose e SAT iguais, 2.230 pares de PNG. Picos independentes 54 entradas, 15 sprites e 240 pixels por linha, sem excesso. Ashura e Glames mantêm zero diferenças nos 2.073 pixels opacos. Sem teste físico.
- Reproduzir da raiz com scripts em build/t264, python -B para probe.py 28, pack.py, disc.py, verify.py, compare.py, render.py, audit.py, desert.py e report.py. Depois de pack.py e antes de disc.py usar pwsh -File build/t264/build.ps1 V para NTSC e PAL. Antes das auditorias usar pwsh -File build/t264/run.ps1 R stage4 para t263b e t264d, repetir para t264d com stage5,castle,observe,roof,keep e executar pwsh -File build/t264/retry.ps1. Evidências em build/t264/index.html, tiles.png, attacks-V.png, preserved-V.png, damage.png, exit.png e CSVs. Em cada CUE 55 referências, 52 arquivos ISO, somente oito módulos STAGE4 mudaram. build/stg1a-rooftops-20261212/t264d-{NTSC,PAL}/valis3.cue. SHA-256 ISO NTSC ef82a9a1d3a187f9f59cb28742f470b0b3d13af9c2a29e3740d490e48dafbac7 e PAL 7aecf0d55e5076467c0953422d87ab7c112ce118c767136335400aac97dbec62. dist preservado (66 hashes), builds anteriores intactos, sem commit. T264 concluído.

### T265 — STG4B, bordas de vídeo e dano, final t265k (25/12/2026)

- Base t264d, referência de temporização t263b original de build/t264/t263b-{NTSC,PAL}/{desert,life}. Em GX, saída NTSC q.11550 y34 x188..190 de 3 para 0 divergências. Último pixel de céu em x187. Retorno PAL q.10541 y39 x26..33 de 8 para 0, primeiro pixel de céu em x34. Nessa imagem inteira restam 20 diferenças contra t263b, todas do tiro congelado já recolorido no t264d. Nenhum ajuste em gráficos, dados de jogo, controles, conversão RGB ou filtros de captura.
- game/src/sandguard.h mantém guard_restore_sky fora do laço compilado com noinline,cold. game/src/stage4a_capture.c dá 12 ciclos (3 NOP) antes de desabilitar a tela na perda de vida em PAL. Após o DMA, 10 ciclos davam x33 e 12 davam x36. Antes do apagamento, 8 davam x30 e 12 deram x34. Mapa e paleta continuam voltando juntos no último quadro congelado q.10540. Morte q.10495 e retorno com 24 HP q.10541. A primeira variante t265 já acertava NTSC e a t265i acertou PAL. A t265j resolveu os dois resíduos, mas o código compartilhado deslocou a entrada de Ashura em um quadro. Na t265k, game/makefile compila game/src/stage4b3_capture.c com STG4B_GUARDIAN_ROOM só para STAGE4B3.MMD. Esse módulo é idêntico ao do t265j e os outros 51 arquivos são idênticos aos do t264d por região. Os 26.163 registros de rota da fase 4 coincidem integralmente com t264d em cada região. No ensaio adicional de morte de Ashura em PAL, 96 quadros iguais às duas bases, morte q.18515, retorno q.18561.
- Comparação RGB direta dos 4.072 quadros normais e 368 quadros de morte nas duas regiões. Contra t264d mudaram exatamente 11 pixels em dois quadros, todos voltaram ao valor do t263b. Contra t263b, 71.728 pixels nos ataques em 1.324 quadros normais e 3.344 nas mortes. Zero fora das correções exatas do T264. A repetição integral inclui os 96 pares de amostras originais de morte, com igualdade em RGB, VDP e traço. A repetição do t263b tem diferenças de bytes de estado do GX antes do bloco do VDP, discriminadas em replay.csv. Não se afirma igualdade do estado completo do emulador.
- ROM USA fornecida, mesmo SHA-256 do T264. Nova execução GX NTSC de Zalude na sala 28 em cópia temporária, 530 quadros de 680 a 1209. Golpes 858/1028/1096/1207. Vermelho em 860–865, 1030–1035, 1098–1103 e 1209, último quadro capturado. São 19 observações, três sequências de seis e início da quarta. Mudam 11 entradas da linha 1 e nove são usadas pelos ataques. Comparação MD 1024/1032 e port 10911/10914. Nos dois discos o guardião pisca sem recolorir os ataques. Em 19 golpes não letais o corpo some nos deslocamentos 2, 4, 6, 8 e 10, 95 quadros. Mantidas a subida das invocações, investida, base vermelha, HUD, cenário e combate. Mesma origem TJCD0009 e RomProvenance do T264, sem extração nova.
- 12/12 rotas de controle GX. Guardião 47/61 cores q.10464 nas duas regiões, máximos desde q.2450 de 47 NTSC e 48 PAL no telhado q.4855. 12.734 registros de duelos e 2.230 pares de PNG, máximos independentes de 54 entradas, 15 sprites e 240 pixels por linha. Paleta normal do anel e invocações com 0/2.243 divergências por região, Ashura e Glames com 0/2.073. Planos da arena com 57.344 pixels idênticos. Mesmas 16 etapas DMA, SAT $B800, janela de Glames $D000 e divisão em $220000. Resultado específico aos binários e ao GX, sem teste físico.
- Evidências em build/t265/index.html, edges.png, damage.png, tiles.png, attacks-*.png, preserved-*.png e CSVs. Da raiz, scripts em build/t265 com python -B para probe.py 28, disc.py, ice_retry.py t265k PAL e ice_check.py. Usar pwsh -File para build.ps1 NTSC t265k e PAL em pastas novas, validate.ps1 t265k, retry.ps1 t265k, full.ps1 t265k e measure.ps1. Preservar as referências existentes, inclusive full, ice-retry, trial-j e as tentativas de temporização. A conferência de dist antes e depois abrange 156 arquivos recursivamente, inclusive os 66 da raiz. Sem commit.
- CUEs em build/stg1a-rooftops-20261212/t265k-{NTSC,PAL}/valis3.cue, 55 referências cada. SHA-256 ISO NTSC a2bfbc75515c9a60646f7eaee7a2d05deb46529aeb23cdcd3c5edbe62a758761 e PAL fa306335ff4508693ac85d9154bf569b5a7258300f8d928d9a736ea6bbec966c. T265 concluído.

### T266 — dano do guardião de STG4B, final t266e (25/12/2026)

- Base t265k sem commit. Genesis Plus GX, ROM USA fornecida com o mesmo SHA-256 de T265. Sala 28 de Zalude em cópia temporária, quadros 680..1249. Os primeiros 530 registros NTSC e os estados amostrados repetiram T265. Quedas de HP em 858/1028/1096/1207/1234 a 59,923 Hz e 960/1130/1203/1233 a 49,701 Hz. Em todas, o corpo permanece na SAT de +0 a +10. Vermelho de +2 a +7, normal em +8. São seis quadros também em PAL forçado na ROM USA, cerca de 100,1 e 120,7 ms. Não é medição de um cartucho europeu.
- O wrapper existente game/src/stage4b3_capture.c habilita STG4B_GUARDIAN_ROOM em sandguard.h e stage4a_capture.c. Contador de vídeo separado de hit_flash, sem alterar a invulnerabilidade, armas, vida, IA ou morte do guardião. As 15 cores opacas de dano da linha 1 da ROM ($12E08, normal $6988) passam à linha 2. Nove cores dos ataques usam a linha 0, índices 6 e 8..15. Para poupar as bases 1464/1468 do tiro baixo e 456/464 da invocação emergente, oito tiles livres em 408..415 recebem cópias antes da tela ligar. Os índices 6/7/9 passam a E/F/D da linha 1, mantendo 08A/046/00C. A SAT prepara a troca um quadro antes da CRAM e volta junto com ela. Mesmos binários gráficos, subida, investida, lançamento baixo, HUD e cenário do PCE. Mesma procedência RomProvenance de T264, TJCD0009 faixa 2 INDEX 01 setor 225, MODE1/2352 bytes 16..2063, STG4B setor relativo 584, tabela $A7E4 no banco $85. Sem nova extração.
- A primeira tentativa deslocou a saída NTSC e os retornos. T266b isolou o contador e recuperou os retornos. T266c retirou da sala a fonte usada apenas por Ashura, voltando de 56 a 55 setores e restaurando a entrada em 9615 NTSC e 9597 PAL. Mais quatro ciclos antes do apagamento NTSC corrigiram os três pixels restantes. T266d foi interrompida pelo reinício do Docker. T266e foi recompilada em sequência. Só STAGE4B3.MMD mudou contra T265k nas duas ISOs, 111.892 e 111.896 bytes, 51 outros arquivos iguais, 55 referências por CUE. As 16 etapas DMA, 24+496 tiles antes da SAT em $B800, a divisão de Glames e a janela $D000 foram verificadas. Planos da arena com 57.344 pixels idênticos nas duas paletas.
- Por região, 19 golpes não letais da rota principal e cinco com tiros baixo e alto na rota extra, 144 quadros vermelhos. O corpo aparece nos 95 quadros antes omitidos na rota principal. Derrota em 11121 e saída preservadas. Anel e invocações com 0/2.243 divergências de pixels opacos em cada paleta, Ashura e Glames mantêm 0/2.073 em cor normal. O corpo mantém a pixel art do port. Aplicando a mesma paleta de dano em cinco poses registradas pelos limites opacos, há 128/0/16/53/52 posições diferentes contra a ROM, dez delas no contorno. Sem alegar equivalência das demais poses.
- 12/12 rotas por controle no GX. Picos desde 2450 de 47/61 NTSC e 48/61 PAL no telhado em 4855. Guardião 47/61 em 10464 nas duas regiões. 12.734 registros dos duelos, 2.230 pares de PNG e máximos independentes de 54 entradas SAT, 15 sprites e 240 pixels por linha. Conferidos 26.163 registros da fase 4 por região, apenas contagens de cor diferentes durante o efeito. Sem teste físico.
- Em 5.074 quadros RGB, 4.072 da sala, 368 de morte e 634 de tiros, zero diferenças fora das máscaras do dano, corpo e correções de T264 contra T263b. Saída NTSC 11550 y34 termina em x187. Morte 10495 e retorno 10541 com 24 HP, PAL y39 começa em x34. Os 368 quadros da morte sem revidar são iguais à T265k. No teste extra o tiro alto mata Yuko em 10627 com hit_flash preso em 1. Na T265k o corpo sumia, agora continua visível no congelamento e a última lista ainda aparece sobre o início da sala em 10674 por um quadro. No retorno PAL extra 10673 os oito pixels de céu x26..33 y39 voltam ao T263b, primeiro pixel em x34. Única diferença fora das máscaras contra T265k. Ver retry.png e checked.log.
- Evidências em build/t266/index.html, damage.png, attacks.png, tiles.png, body.png, retry.png, edges.png e CSVs. Scripts sob build/t266 executados da raiz. Para reproduzir em destinos novos usar python -B com probe.py 28 e probe.py 28 PAL, pwsh -NoProfile -File com build.ps1 NTSC t266e e build.ps1 PAL t266e, depois validate.ps1 t266e e retry.ps1 t266e. Usar python -B com disc.py e ring.py R V para R t263b, t265k e t266e e V NTSC e PAL. Em measure.ps1 a comparação ampliada com T263b foi executada separadamente por desert.py, seguida de compare.py e audit.py. Concluir com sheets.py, body_sheet.py e report.py. Preservar as pastas e logs existentes. Os 156 hashes recursivos de dist conferem. Sem commit.
- build/stg1a-rooftops-20261212/t266e-{NTSC,PAL}/valis3.cue. SHA-256 das ISOs NTSC e8a65b0f7d3740d64a18c52db1b6d538ba867d52aa4635fd45d6e94630906cc6 e PAL f176633132004de1d8f3c5f836a0004405ae7f6552cd6a11757d9dda6901ac1e. T266 concluído.

### T267 — corpo do guardião e retorno de Yuko, final t267b (25/12/2026)

- Base local t266e sem commit, cópias dos arquivos de partida em build/t267/base. Genesis Plus GX, ROM USA fornecida, SHA-256 6404ca8b868d3eaa8939a53ffc8a14e2c53dabdbf80fafcb23f99b5f3beca52a. Sala 28 de Zalude em cópias temporárias. Novas execuções de 680 a 1249 em NTSC e PAL forçado reproduziram os 570 registros e estados amostrados de cada região do T266. Origem PCE conferida com RomProvenance, TJCD0009 faixa 2 MODE1/2352, INDEX 01 setor 225, zero no split, dados 16..2063, STG4B setor relativo 584 (809 absoluto), banco $85 em $A000, tabela $A7E4 e banco gráfico alternativo já identificado. Mesmo SHA-256 do bloco em source.csv, sem nova extração HuC6280.
- Registro pelos limites opacos, espelho horizontal do MD. Quadros MD 680/959/967/707/714 contra tiles 976/1176/1232/1040/1088, poses PCE 75/79/80/76/77. As diferenças de 128/0/16/53/52 caíram a 0/0/0/0/0 por região. São 239 mudanças de cor e dez de silhueta em 23.296 posições, 13.992 opacas no resultado. Índices 4bpp, transparência e cores de dano idênticos à referência. A linha 2 normal continua a do port, com 12.079 posições de cor diferentes da paleta normal MD. A equivalência de dano é das cinco poses registradas.
- Em tools/pack_phase4.py, guard_body aplica 154 alterações únicas em 16 peças, com verificação do índice original. Os cinco pontos 2→0 na peça 1080 afetam duas poses. Doze peças compartilhadas têm variantes nos tiles 368..383 e 416..447, lacunas da carga inicial de 640 tiles. Só os descritores das poses registradas apontam para as variantes. Descritores e pixels das poses 78/81/82/83/84 intactos, incluindo investida e lançamento. A 83 foi composta do banco, sem ocorrência na rota gravada. game/res/gfx/phase4b2.bin mantém 77.850 bytes, SHA-256 e2eaf968934e66b7c8adc7ee8fe191bc59824d2cb73ab7a7f4a56cd980b8000b. Sem alteração final no wrapper ou em sandguard.h.
- A tentativa t267 antecipou a atualização do plano A e alterou a varredura. A morte comum também mostrava o corpo com tiles parcialmente substituídos por cemetery_load. Em t267b, só no ramo STG4B_GUARDIAN_ROOM de reset em game/src/stage4a_capture.c, a escrita em $B802 encerra a SAT na entrada 0 já fora da tela, logo após religar o vídeo. Sem alterar o relógio do combate, a câmera ou o instante da habilitação. Morte normal 10495, retorno com 24 HP em 10541, fundo sem sprites em 10542, Yuko e HUD em 10543. Tiro alto 10627, hit_flash em 1, corpo visível até 10672, retorno com 24 HP em 10673, sala sem sprites em 10674, Yuko e HUD em 10675. Os primeiros quadros com Yuko são idênticos a t266e e t263b. As listas antigas de 46 e 48 entradas deram lugar a uma entrada invisível nos dois quadros da respectiva recarga.
- Bordas de t263b preservadas, inclusive NTSC 11550 y34 até x187 e PAL 10541/10673 y39 desde x34. Em cada morte, frente a planos estáticos, permanecem 25 pixels da troca de rolagem em NTSC x0..23 y97..99 no segundo quadro e 219 em PAL x0..7 y193..223 no primeiro. Todos idênticos aos de t263b e t266e. Ver seams.png e timing.csv. Em 5.074 quadros RGB (4.072 da sala, 368 de morte e 634 de tiros), 145.056 pixels mudaram contra t266e e 1.559.514 contra t263b. A recomposição em ordem SAT com índices, CRAM e planos explica todas as diferenças, sem pixels fora da máscara, faltantes ou de cor incorreta. Os 26.163 registros da fase 4 em cada região coincidem integralmente com t266e.
- 19 golpes não letais mais cinco na rota extra por região, 144 quadros de dano de +2 a +7, normal em +8, derrota em 11121. Anéis e invocações mantêm 0/2.243 diferenças em cada paleta. Base vermelha, subida, tiro baixo, HUD, 57.344 pixels da arena e os 0/2.073 de Ashura e Glames preservados. Verificadas as 16 etapas DMA, blocos de 24 + 496 tiles antes da SAT $B800, divisão de Glames e janela $D000. As quatro linhas passaram pela verificação separada genesis61.py sem perdas, sem reordenar a CRAM dos discos. 12/12 rotas por controle, pico desde 2450 de 47/61 NTSC e 48/61 PAL. Luta em 47/61 em 10464 nas duas regiões. 12.734 registros de duelos e 2.230 pares de PNG, máximos independentes de 54 entradas SAT, 15 sprites e 240 pixels por linha. Sem teste físico.
- Evidências em build/t267/index.html, body.png, silhouettes.png, exclusive.png, retry.png, life.png, edges.png, seams.png, damage.png, attacks.png, tiles.png e CSVs. Scripts sob build/t267 executados da raiz. Para repetir em destinos novos, adaptar os caminhos de saída e a revisão preservando base e referências. Usar python -B para probe.py 28 e probe.py 28 PAL, derive.py, pack.py, depois pwsh -NoProfile -File com build.ps1 NTSC t267b e build.ps1 PAL t267b em sequência. Rotas de validate.ps1 t267b executadas por blocos, retry.py e ring.py t267b V com V NTSC e PAL. Conferência de fontes em validate.ps1 t267b -CheckOnly. As etapas de measure.ps1 incluem disc, timing, verify, damage, poses, budget, desert, compare, audit e pranchas. report.py também confere os dois manifestos de dist. Usar as capturas históricas de t263b e t266e sem sobrescrevê-las.
- Discos build/stg1a-rooftops-20261212/t267b-{NTSC,PAL}/valis3.cue, com 55 referências cada. Só STAGE4B3.MMD mudou entre os 52 arquivos de cada ISO contra t266e, 111.912/111.916 bytes em 55 setores. Entrada em 9615/9597. SHA-256 das ISOs NTSC 8fbccd7c63f0e9910fb0f0c9e559af80848726e51c472f67c53396fe4350d28b e PAL 4cfe147d65bdc33f1a21d3820dbd3becb792d8f1f570f461225efabeac2ceebf. Os 156 hashes recursivos de dist conferem com o início e o T266. Builds anteriores preservados, sem commit. T267 concluído.

### T268 — rolagem na volta do guardião de STG4B, final t268d (25/12/2026)

- Base local t267b sem commit. Única alteração final de código em game/src/streamed_corridor.h, sob STG4B_GUARDIAN_ROOM do wrapper stage4b3_capture.c. Reset, interrupção da SAT em $B802, guard_restore_sky, HScroll normal, combate e arquivos gráficos preservados. O preenchimento integral na origem inclui a entrada da sala e a recarga. Após ler o controle, update_plane chama guard_load_origin no plano A. Grava A0..31 e B0..31 com incremento 128, muda o incremento para 2 e zera os dois deslocamentos com uma escrita longa. Só então prepara A32 e B32 com incremento 128. last_b=0 impede nova carga do plano B. stage_scroll restaura o incremento 2 e aplica a câmera real. A arena começa em A32 e B16 nos anéis de 64 colunas. Em PAL, a antecipação de A32 substituía a coluna esquerda ainda visível. Em NTSC, os deslocamentos anteriores persistiam nas linhas 97/98/99, com 3/9/13 diferenças.
- Tentativas preservadas em build/t268 e nos destinos de disco correspondentes. T268 no reset logo depois da SAT eliminou os resíduos de rolagem da morte comum, mas atrasou os 24 HP em um quadro e deslocou as bordas. T268b ao fim do reset recuperou a vida e o PAL, sobraram 26 pixels na borda NTSC. T268c corrigiu a morte comum. Na rota do tiro alto a transferência atravessou a leitura seguinte do controle. Yuko adiantou dois pixels, 597 diferenças em 10675 nas duas regiões e quatro pixels extras na borda PAL em 10673. T268d recolocou o trabalho na rolagem. Ver trials.csv. A execução com o controle pressionado é essencial para detectar essa regressão.
- Genesis Plus GX, controles reais das rotas sem revidar e de tiro alto. Morte 10495/10627, retorno com 24 HP em 10541/10673, primeiro quadro de Yuko e HUD em 10543/10675 idêntico a T267b e T263b. SAT com uma entrada invisível nos dois quadros de cada recarga. Tiro alto preserva hit_flash em 1 e o corpo até 10672. Retornos NTSC y90 x0 e PAL y39 x34. Saída NTSC 11550 y34 último pixel x187. Entradas em 9615 NTSC e 9597 PAL.
- Zero divergências nos 57.344 pixels de cada um dos oito quadros de recarga. Na primeira imagem a referência usa a arena de T267b do quadro imediatamente anterior, com a mesma borda de vídeo. Na segunda usa o início estável de T267b em 9615/9597, também conferido com o mapa completo do retorno. Sem apagar ou recortar pixels da captura. NTSC 10542 e 10674 x0..23 y97..99 de 25 para 0 por retorno. PAL 10541 e 10673 x0..7 y193..223 de 219 para 0. Contra T267b somente 488 pixels nesses quatro quadros, 5.070 quadros iguais. Contra T263b mudaram 1.560.002 pixels. Recomposição dos planos e sprites em ordem SAT nos 5.074 quadros, zero fora da máscara, faltantes ou incorretos. Coordenadas e RGB em corrections.csv. As duas imagens PAL corrigidas passaram de 19 para 16 cores.
- Auditoria independente das 5.074 capturas do VDP contra T267b. CRAM e listas SAT iguais. A VRAM de fim de quadro tem diferenças temporárias em cinco capturas. Na entrada NTSC 9613, vídeo desativado e RGB idêntico, 16 palavras em A32, 26 em B32 e uma no HScroll B ($BC02). Nos primeiros quadros de cada recarga, 12 palavras em NTSC (11 em A26 e uma em A27) e 18 em PAL (16 em A32 e duas em B7). Em todos os casos a VRAM já coincide no quadro seguinte. Ver vdp.csv, vram.csv e scroll.csv. A captura parcial do primeiro quadro serve apenas ao diagnóstico das escritas.
- Mesma origem TJCD0009, faixa 2 MODE1/2352, INDEX 01 setor 225, dados 16..2063, STG4B relativo 584, banco $85 tabela $A7E4. RomProvenance e SHA-256 em source.csv, sem nova extração. phase4b2.bin idêntico a T267b. ROM USA local de T267, sala 28, 570 registros e estados amostrados reproduzidos por região, PAL forçado. As 249 diferenças corrigidas nas cinco poses continuam em zero sob a paleta de dano, 13.992 pixels opacos e 23.296 posições. Paleta normal do port preservada, 12.079 posições diferentes da normal MD. Poses 78/81/82/83/84 intactas, 83 conferida no banco. Anéis e invocações 0/2.243 por região em cada paleta, Ashura e Glames 0/2.073 em cor normal. Mantidos subida, investida, lançamento e base vermelha. 19+5 golpes não letais por região, 144 quadros vermelhos de +2 a +7, normal em +8, derrota em 11121. Verificadas 16 etapas DMA, 24 + 496 tiles antes da SAT $B800, divisão de Glames e janela $D000.
- 12/12 rotas GX por controle. Luta em 47/61 cores no quadro 10464 nas duas regiões. Picos desde 2450 de 47 NTSC e 48 PAL no telhado em 4855. Quatro linhas de CRAM conferidas separadamente com genesis61.py sem perdas. 26.163 registros da fase 4 por região, 12.734 registros dos duelos e 2.230 pares de PNG iguais à T267b. Máximos independentes de 54 entradas SAT, 15 sprites e 240 pixels por linha. Sem teste físico.
- Evidências em build/t268/index.html, seams.png, life.png, retry.png, edges.png, damage.png, attacks.png, body.png e CSVs. Scripts sob build/t268, executados da raiz. Para repetir usar destinos novos preservando base, capturas e logs. Com python -B executar probe.py 28 NTSC e probe.py 28 PAL. Com pwsh -NoProfile -File executar em sequência build.ps1 NTSC t268d e build.ps1 PAL t268d. Usar validate.ps1 t268d (rotas via run.ps1, executadas por blocos), retry.ps1 t268d, ring.ps1 t268d e validate.ps1 t268d -CheckOnly. Etapas de measure.ps1 com disc, timing, trials, verify, damage, poses, budget, desert, maps, compare, audit, sheets, body_sheet, seams e report. A conferência completa da VRAM foi executada à parte, incluindo check_maps.py. Os índices dos ataques estão em attack-indices.csv. Sem commit.
- Discos build/stg1a-rooftops-20261212/t268d-{NTSC,PAL}/valis3.cue, 55 referências cada. Apenas STAGE4B3.MMD mudou entre os 52 arquivos das ISOs contra T267b, 112.144/112.148 bytes em 55 setores. SHA-256 das ISOs NTSC aedcf94f6b25c0c688191ef29c6ed0ca3de45ae0f7d72d86d5175f60cd0ca3b1 e PAL 673ff7570589e99fb41991079c3dd91f3ce4f3602a12433d02e9fa086cb7c651. Conferidos 156 hashes recursivos de dist contra o início e a T267b. Builds anteriores preservados. T268 concluído.

### T269 — paleta normal do guardião de STG4B, final t269r (26/12/2026)

- Base local T268d sem commit, cópias em build/t269/base. Mesmo TJCD0009, faixa 2 MODE1/2352 INDEX 01 setor 225, dados 16..2063, STG4B setor relativo 584 (809 absoluto), banco $85 tabela $A7E4. RomProvenance e hash em source.csv. Reempacotamento da sala sem nova extração. ROM USA local com hash do T267, sala 28 em cópias temporárias, 570 registros por vídeo reproduzidos no Genesis Plus GX. CRAM 1 normal $6988 e dano $12E08.
- Quadro MD espelhado 680/959/967/707/714 contra CD 10394/10452/10546/10757/10765, tiles 976/1176/1232/1040/1088, PCE 75/79/80/76/77. Pelos limites opacos e CRAM real de cada captura CD, normalVsMD caiu de 2483/1984/2796/2430/2386 para zero em todas, 12.079 → 0 por região, 13.992 pixels opacos em 23.296 posições. Zero em índices, contornos e dano. Mesma referência USA para os dois discos. A ROM USA em PAL forçado também confirmou a paleta e quatro formas. Não houve pose 75 idêntica nesse trecho PAL. Exclusivas 78/81/82/83/84 preservadas, 83 conferida no banco.
- Só STAGE4B3.MMD mudou entre os 52 arquivos por ISO. Wrapper stage4b3_capture.c existente, mudanças em sandguard.h, stage4a_capture.c, tools/pack_phase4.py e game/res/gfx/phase4b2.bin (77.850 bytes). guard_palettes permuta os índices do céu e ataques. Com a linha 2 MD normal ou vermelha, anéis e invocações em voo usam os mesmos índices do corpo, liberando a linha 0 para 460/468. Em 10800 os três coexistem. Bases 408/412 em D/E/F da linha 1. A SAT programa a CRAM do próximo VBlank, linha 2 local nas exclusivas e a partir de 11154 após derrota em 11121. Céu restaurado no último congelamento, bases e atores após cortar a SAT em $B802. O primeiro protótipo deslocou a RAM comum e atrasou a rolagem. Ajustados o tempo de restauração e o apagamento. Ensaios preservados.
- Mortes em 10495/10627, 24 HP em 10541/10673, sala em 10542/10674, Yuko em 10543/10675, uma entrada invisível nos dois primeiros quadros de cada retorno. Zero resíduos nos oito quadros, inclusive os antigos 25 NTSC e 219 PAL. Retornos y90 x0 NTSC e y39 x34 PAL, saída NTSC 11550 y34 x187. Mais 1.564 quadros de retorno iguais à T268d incluindo inimigos em 10708/10821. Em 5.074 quadros, 1.715.030 pixels diferentes em 706 quadros por região contra T268d, todos previstos pela SAT anterior só nas cinco poses normais. Zero faltantes, externos ou incorretos. Contra T263b mudaram 4.700.784 pixels. Fora das peças, paletas empacotadas e atributos SAT, 93 palavras temporárias nos planos, 42/47 na entrada apagada 9613/9595 e duas por retorno NTSC, resolvidas no quadro seguinte. Ver columns.csv.
- Dano de +2 a +7, normal em +8, 19+5 golpes e 144 quadros vermelhos por região. Ataques 0/2.243 nas duas paletas, Ashura e Glames 0/2.073 na normal. Conferidas 16 etapas DMA, 24+496 tiles antes da SAT $B800, Glames e janela $D000. 12/12 rotas, picos desde 2450 de 47/61 NTSC e 48/61 PAL, luta 47 em 10594. 26.163 registros da fase 4 por região, 12.734 dos duelos, 2.230 pares de PNG. Máximos de 54 entradas, 15 sprites e 240 pixels por linha. Sem teste físico ou morte durante a subida.
- Evidências em build/t269/index.html, body.png, gameplay.png, exclusive.png e CSVs. Para repetir em destinos novos, adaptar revisão e caminhos. Scripts em build/t269 pela raiz com python -B, probe.py 28 NTSC e PAL, pack.py. Com pwsh -NoProfile -File, build.ps1 NTSC t269r e depois PAL t269r, validate.ps1 t269r, retry.ps1, ring.ps1 e reentry.ps1 (também t268d). Etapas de measure.ps1 incluindo check_maps.py, shared.py, reentry.py e report.py. Após colisão do nome select.py, renomeado para select_trial.py e rotas repetidas. Conferência das colunas e pranchas concluída separadamente, report-final.log. 156 hashes de dist intactos.
- build/stg1a-rooftops-20261212/t269r-{NTSC,PAL}/valis3.cue, 55 referências por disco, módulo em 55 setores com 112.060/112.012 bytes. SHA-256 das ISOs NTSC e69e8a66b262d100bb49df6b0ea4b574248d4c8f8b9c94b4c2b256b341f5effb e PAL b0118f61882b2c7ddf0305d8e08eff120a69783174a15a77e4c76c1e97281636. Sem commit. T269 concluído.

### T270 — morte na subida, final t270h (26/12/2026)

- Base T269r local sem commit. Em STAGE4B3, sandguard.h mantém a linha 2 para voo e anel quando ativa. stage4a_capture.c mantém a SAT estabilizada nos últimos 32 quadros, corta o elo antes de devolver a linha 0 e alinha o PAL pelo contador horizontal. streamed_corridor.h chama a restauração após HScroll, inclusive B33..47. RAM comum, arte, 16 etapas DMA e dist (156 hashes) preservados.
- GX desde o boot, controle nos dois discos e na referência. Por região, 276 pixels corrigidos nos últimos congelados, 21/96 nas mortes 10495/10627, 57/36/66 em 10797/10799/10897. Topos 460/468, idades, bases D/E/F, voo, anel e HUD. Em 10897 a própria subida mata Yuko, dano 10896..10901 e normal em 10902. Retorno +46 com 24 HP, sala +47, Yuko +48. Inimigos 10708/10821/10990/10992/11090. Zero resíduos, y90 x0 NTSC e y39 x34 PAL. Mais 30 pixels de borda corrigidos nas rotas novas. Saída NTSC 11550 y34 x187.
- 12 rotas, 47/61 na luta. 0/13992 opacos em 23296 posições, exclusivas mantidas (83 no banco), 0/2243 ataques por paleta. Mesmo TJCD0009 faixa 2 STG4B setor 584, sem nova extração. Sem teste físico.
- build/stg1a-rooftops-20261212/t270h-{NTSC,PAL}/valis3.cue, hashes em build/t270/disc.csv. Evidências em build/t270/index.html. Pela raiz em destinos novos, python -B probe.py 28 por região e pwsh -NoProfile -File build/t270/build.ps1 NTSC t270h depois PAL. Scripts em build/t270, run para referência, validate para candidato, retry, ring, rises e reentry para ambos, allchecks.ps1. Logs finais -2 substituem primeiras verificações de shared, freeze, sheets, body_sheet e report após ajustar a leitura da paleta no segundo quadro, x32 das rotas antigas e UTF-8. Ensaios de calibração separados. T270 concluído.

### T271 — volta ao guardião e segunda morte de Yuko, final t271f (26/12/2026)

- [Relatório e comparador local](../build/t271/index.html), [antes e depois em PAL](../build/t271/final/pal-12019.png), [duas mortes](../build/t271/final/duas-mortes.png), [gelo e espada](../build/t271/final/gelo.png) e [reprodução](../build/t271/final/REPRODUZIR.md). Base T270h local preservada. O HEAD observado durante a conferência, e10f7c9, já inclui os dois fontes testados. Os 85 arquivos de entrada por região coincidem com o jogo local. Nenhum novo recurso gráfico. Mesma mídia TJCD0009, faixa 2 MODE1/2352, INDEX 01 setor 225, dados 16…2063, STG4B relativo 584, absoluto 809, banco $85 tabela $A7E4. Sem nova extração.
- No PAL, rota ring-ring, a segunda morte em 11973 deixava 13 pixels em 12019, x151…165 y40. A peça da invocação com idade 98 em 12018 começava em x151 y36. Sua posição antiga, a linha 4 do tile 452 recarregado com os atores do deserto e a CRAM ainda ativa reproduziram os 13 pixels. A SAT já aparecia vazia no fim do quadro. Em game/src/stage4a_capture.c, o reset PAL de STAGE4B3 corta o elo em $B802 antes de religar o vídeo e mantém a borda pela leitura horizontal. Em game/src/cemetery.h e stage_load, usa a largura fixa de 192 amostras e lê site_count=5 só na entrada. T271e foi o ensaio. T271f recompilado dos fontes do jogo. Em 12019, 23 → 16 cores e zero resíduos. Ver final/changes.csv e delta-12019.png.
- Genesis Plus GX por controle desde o boot, sem editar RAM ou carregar estado nas provas de disco. Nove sequências por região, cada uma com duas mortes na mesma partida, também capturadas em T270h. 52.388 quadros de STAGE4B3, 3.004.137.472 posições RGB565 sem máscara, zero divergências contra a composição. Contra T270h, só os 13 pixels do PAL. SAT, CRAM, VRAM inteira e registros de fim de quadro iguais nos 52.388 pares. Os vídeos das duas regiões divergem somente pela janela de exibição das recargas no intervalo comum. Arquivos final/twice.csv, coverage.csv, sha256.csv, banks.csv, reloads.csv e afterlife.csv.
- Vidas 3 → 2 → 1, 24 HP em +46, sala em +47, Yuko e três corações em +48. Trava 2 com 15 HP, guardião com 120, semente $7A16, idades zeradas e projéteis retirados. Na rota do tiro alto, travas 10378/11358, mortes 10627/11973 e recargas 10673/12019. No gelo seguido de espada, a mesma subida mata em 10897 e 12146 no passo 504, idade 2, x160. Danos 6 e 4, contadores iniciais 24 e 10. O tipo de magia 8 permanece inativo com magic_fx=0. O bit de gelo da espada sem vida é substituído no reuso. O efeito não chega à segunda luta. Nas 18 sequências, 391 quadros desde a segunda recarga contra o primeiro retorno de red-red sob o mesmo avanço, 0/7.038 em RGB, CRAM e rolagem. Diferenças de VRAM entre vidas apenas na SAT desligada ou fora da tela, registradas em afterlife.csv. Inimigo em +147 após cada segunda recarga.
- 59 endereços BSS iguais. guard_load em $FFC01A continua em 16 para restaurar a sala e reinicia em 1 na nova trava. guard_palette em $FFC032, corpo ativo na etapa 16, visível no quadro seguinte. 612 transferências nas 36 entradas, 24 tiles em $3800 e 16 × 31 de $7A00 a $B7FF antes da SAT. Fontes NTSC $2174B6 e PAL $217482. Céu B16…47 verificado nas três linhas, incluindo B33…47. HScroll A/B −1280/−640 no corte e 0/0 no quadro seguinte. RAM de jogo preservada. Datas do descritor ISO, pilha 68000, SR/PC do BIOS e pilha e amostra R do Z80 detalhados em final/iso-dates.csv, memory.csv e memory-detail.csv.
- A regressão cobre também a entrada PAL apagada. Em 9580 o endereço de escrita avançou de $73CE para $73D2 sem diferença de VRAM. Em 9595, A[2,27] em $CD84 já recebeu $2160 e o endereço avançou para $CE04. VDP idêntico no quadro seguinte, antes da primeira imagem em 9597. Os primeiros testes de mapas e recheck documentam o diagnóstico. A execução válida em final/confirmed/results.txt passou nas 18 etapas, incluindo os valores exatos e a convergência. Ver final/vdp-entry.csv e seal-2.log.
- T270h preservado nos retornos 10495/10627/10797/10799/10897, y90 x0 NTSC, y39 x34 PAL, saída NTSC 11550 y34 x187. ROM USA sala 28, 570 registros por modo. 0/13.992 opacos em 23.296 posições por região, exclusivas 78/81/82/83/84 mantidas, 83 no banco e forma 75 da referência NTSC. Anéis e invocações 0/2.243 em cada paleta, vermelho de +2 a +7 e normal em +8. 12 rotas passaram, 26.163 registros da fase 4 por região, 12.734 dos duelos e 2.230 pares de PNG. Luta 47/61, pico geral PAL 48 no telhado. Limites de sprites e quatro linhas de CRAM verificados.
- Discos [NTSC](../build/stg1a-rooftops-20261212/t271f-NTSC/valis3.cue) e [PAL](../build/stg1a-rooftops-20261212/t271f-PAL/valis3.cue). Cada CUE usa a ISO local e 54 WAVs relativos em dist. NTSC 52/52 arquivos internos iguais. PAL mudou apenas STAGE4B3.MMD. SHA-256 das ISOs NTSC d125b35bcd42d204935dff3a94c9504caca299a0386bf6a1d2ef40d16e828b00 e PAL 700835313688c23012d706b2fdbbc1d565228bf234dc0d41f33872bd5e0385b8. Os 156 hashes recursivos de dist permanecem iguais. Não houve teste físico nem terceira morte. T271 concluído.

### 27/12/2026 — cantos das plataformas na costa de STG2A

- TJCD0009, faixa 02 MODE1/2352 INDEX 01 00:44:65, setor 344, mesmos 40 setores e BAT 344-0.npy, sem extração nova. pack_coast_full.py conserva o contorno externo com $1B7/$1C7/$1D7 e trata as junções $10C/$10D/$15D/$1C9/$1CA conforme a vizinhança. Para caber nos 146 padrões em 640..785, a faixa x=2816 reutiliza $14F e $264 em lugar de $255 e $265. Adaptação visual com 90 pixels opacos retocados e 2179 transparências preenchidas, sem abrir novos furos. Mesmas células vazias e três camadas de colisão idênticas em bytes. Nove testes de tools/test_stage_palette.py passaram.
- [Comparação PAL dos quatro locais e da faixa vertical](../build/stg1a-rooftops-20261212/cantos2-154221/comparacao.png). Genesis Plus GX, cantos2-154221/compare.py, campos de jogo iguais em 2850 quadros por região e 1800 adicionais na rota inferior PAL. Pico de 50 cores no quadro 3460. A base PAL cantos2-base154221-PAL difere nos arquivos de entrada apenas por coast_full.bin. A referência NTSC inimigo2-1538 também tem diferenças visuais de inimigos. Sem teste em console físico.
- [NTSC](../build/stg1a-rooftops-20261212/cantos2-154221-NTSC/play/valis3.cue) ISO 697b7c09af1baf2d1d1278b2beae1ceda2fbec92d4976373934c5872b1f16f07 e [PAL](../build/stg1a-rooftops-20261212/cantos2-154221-PAL/play/valis3.cue) ISO f0e55031c51676941a7dd6a2bd0c4ab49b6a5cbf7808e22cc3b35e66756cda9d. Sessão interativa e dist preservados.
- Pendência PAL no quadro 4110 do Genesis Plus GX. Yuko, espada e HUD exibem cores incorretas já na base PAL. O recorte x=118..161, y=125..176 é idêntico antes e depois da correção. A captura NTSC não apresenta essa alteração. Os módulos das duas regiões contêm os mesmos dados de atores e paleta da fase. Investigar a CRAM durante a execução. As capturas e ISOs citadas são locais e incluem outras mudanças de desenvolvimento.

### 27/12/2026 — paleta PAL da Yuko, espada e HUD na costa

- Resolvida a pendência do quadro 4110. O caminho PAL de stage2.mmd em game/makefile usa stage1a_init.s para separar a pilha do 68000 do cache da BIOS em $FFFB80. game/src/stage2_state.c reserva o ponteiro salvo apenas em PAL. Sem nova extração, mudanças de arte ou troca da paleta original.
- Genesis Plus GX, build/stg1a-rooftops-20261212/yukopal-4110, probe.py, cram.py, check.py e pairs.py. Nos quadros 2700, 3020 e 4110 voltaram ao normal as entradas 61..63 da CRAM. As 64 entradas coincidem com NTSC nesses quadros e em 2580. [Antes PAL](../build/stg1a-rooftops-20261212/yukopal-4110/oldpal/coast-4110.png), [depois PAL](../build/stg1a-rooftops-20261212/yukopal-4110/newpal/coast-4110.png), [NTSC](../build/stg1a-rooftops-20261212/yukopal-4110/newus/coast-4110.png). Conferidos o segundo diálogo e a entrada da cachoeira até o quadro 5899. Sem teste em hardware físico.
- 2850 quadros por região com os mesmos campos de jogo antes e depois, pico 50 cores em 3460. Entre 280 capturas por região, só três substituições de cor em PAL e nenhuma diferença em NTSC. stage2.mmd.elf NTSC idêntico ao anterior. Nove testes de test_stage_palette.py passaram. [Disco PAL](../build/stg1a-rooftops-20261212/yukopal-4110-PAL/play/valis3.cue) e [disco NTSC](../build/stg1a-rooftops-20261212/yukopal-4110-NTSC/play/valis3.cue) locais, dist preservado.

### 31/12/2026 — STG1A, vídeo no carregamento e sprites da queda

- Em relação a `25fa4b7`, a cidade só habilita o vídeo depois da atualização da paleta no VBlank. No encontro PAL, o VDP aguarda o fim das 240 linhas visíveis. No Genesis Plus GX, os quadros PAL 4164 e 2392 e NTSC 2416 ficaram pretos. A imagem seguinte coincide com a da base. O mesmo ocorreu em PAL 3027 e 2991 e NTSC 3050. Os contadores do jogo não atrasaram.
- As janelas do objeto 22, pose 125, usavam três camadas. A paleta final do Mega Drive tem as mesmas cores nos pares 24/14, 28/12 e 31/15. A conversão preserva os 2.919 pixels opacos e as transparências. O número de peças passou de 20 para 13. O banco continua com 148 tiles para preservar o tempo de DMA no passo 9. São 100 tiles de arte e 48 vazios. Sem nova extração. Após regenerar o atlas nativo e as paletas MD, executar `python -B tools/pack_stg1a_fall_sprites.py` e `python -B tools/test_stg1a_fall_sprites.py`.
- O teste cobre as 1.028 entradas de movimento nas duas alturas. A largura máxima por linha passou de 312 a 256 pixels e o pico foi de 11 sprites. Na rota desde o título até a arena, 151 quadros acima de 256 em PAL e 175 em NTSC passaram a zero. Picos de 48 e 46 cores. Em 14.376 pares de quadros, mesmos campos de jogo, câmera, atores, inventário e CRAM. Em 20 retomadas adicionais, três das 200 imagens mudaram apenas nas janelas da queda. Conferidos 14 estados de cidade com `tools/test_city_video.py`. Sem teste físico ou campanha completa.
- Evidências locais em `build/stg1a-rooftops-20261212/fallfix4110` com `probe.py`, `verify.py`, `c/results.json` e `recheck.py`. Discos de teste `fall4110c-PAL/play/valis3.cue` e `fall4110c-NTSC/play/valis3.cue` na pasta superior. Somente STAGE1.MMD e STAGE1A.MMD mudaram entre 52 arquivos por disco. SHA-256 das ISOs PAL `255d3e502f91b276c0b7fed71b35b64c855ceae6ac679a19ce05f59b6508c6d8` e NTSC `c4b7bb5cfc4eec050f884c1363778c7a41f9775ffee31751954cb9a2b93fae7b`.

### 31/12/2026 — ataques do chefe da cidade no padrão Genesis

- Referência local Valis III (USA).md, sala 25, atores 20/21, rotinas $A51E..$A7B8 e $3E84. Genesis Plus GX 1.7.6, cópia temporária com entrada na sala e X inicial alterados. Diálogo termina em 1095 na captura 1050. Decisões em 1201, 1490, 1746, 2002, 2291, 2580, 2836 e 3092. A subida dura 33 passos. Cinco disparos em 1248..1272 a cada seis passos com mira recalculada. A corrente tem 32 passos de preparo, 12 elos e ponta com alcance de 162 pixels, avança seis e recolhe dois por passo.
- `game/src/stage1_boss.h` atende STG1A e a arena dos saves antigos. Mantidos HP, magia, diálogo e resgate do port. A sequência privada segue os bits baixos da rota de referência sem reproduzir o consumo global de aleatoriedade por outros eventos. Vetores quantizados, animações adaptadas e colisão da ponta aproximada. As duas esferas de 16×16 vêm da pose 28 de city_boss.bin, tiles 616..623. Anel de 8×8 com a mesma paleta. Sem nova extração de CD.
- STAGE1 usa só cabeçalho e paleta de city_roof. STAGE1A deixa de vincular o atlas intermediário da queda. A reserva de 2 KiB evita partir o DMA do passo 9. O makefile conserva os setores lidos antes do encontro com preenchimento externo ao módulo ligado.
- Evidências em `build/stg1a-rooftops-20261212/bossgen1/`. Passaram `tools/test_stage1_boss.py` com MSVC e as rotas `walkf`, `arenaf` e `intf`. Os 14.092 quadros RGB anteriores à arena conferem com fall4110c em duas partidas pelo título e duas retomadas. Arena nos quadros 8074 PAL e 8898 NTSC. Sem excesso na queda. Com jogador parado, picos por linha de 11 sprites e 144 pixels em STG1A e 12 e 152 na arena antiga. Ambas as regiões chegaram ao resgate de Yuko e exercitaram as magias de Cham e Valna com inventário de teste. A rota NTSC com 12 coletas confirmou 20 acertos de fogo. Sem teste físico nem vitória na rota legada.
- Discos locais [PAL](../build/stg1a-rooftops-20261212/bossgen1f-PAL/play/valis3.cue) e [NTSC](../build/stg1a-rooftops-20261212/bossgen1f-NTSC/play/valis3.cue). Apenas STAGE1 e STAGE1A mudaram entre 52 arquivos. ISOs SHA-256 PAL `17014085eda2058392af9cb21801702dec5e4b21dcb34bcab79441eedad1bafc` e NTSC `188b4c00b3d7eb21c71c85af99f833459eac5b87803160530821606ba49d124a`. Mantidos dist e sessões interativas.
