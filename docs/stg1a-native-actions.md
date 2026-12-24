# STG1A: ações nativas — 11/12/2026

A captura `build/pce_parity/native-actions-r2/` executa 205 quadros no
Beetle PCE, a partir de `input/room3-entry/frame-0030.state.gz`, com o disco
retail e a System Card. Não há VBlank sintético nem skips PSG. A sequência é:

```
1=idle,25=II,26=idle,50=II,51=idle,95=run+down,96=idle,145=left,170=idle,175=II,176=idle
```

Os 204 updates comparáveis têm estados completos e vídeo no quadro seguinte.
O primeiro ataque é carregado; o segundo, rápido. Seguem dash à direita,
movimento à esquerda e outro ataque carregado, durante a desaceleração.
O save PCE começa com carga 20, enquanto o CONTINUE GX já está carregado no
início da rota. O primeiro ataque só ocorre no update 25, quando ambos estão
carregados. Não se afirma igualdade do contador de carga antes desse ataque.

`native-actions-r1/` preserva a primeira sondagem: seus dois ataques eram
rápidos, porque o primeiro foi feito antes de completar a carga do save.

## Controles e origem

A entrada libretro II é máscara 1, mas o HuC grava `$02` em `$22/$23`.
RUN+DOWN usa máscara libretro `$28` e grava `$48`. O GX recebe C e
START+DOWN, respectivamente. A rotina `$487C` testa a borda II; `$489C`
compara a carga com `$2B`; `$495F` exige a mesma carga para o dash e
inicializa `$2398` em `$20`. O dash bloqueia a recarga durante seus 32 updates.

Os bytes `$47C9..$48B8` e `$495F..$497F` da CDRAM nativa conferem com o
retail, faixa 2, MODE1/2352, INDEX 01 no setor 225 do BIN, payload `[16,2064)`,
overlay no setor 32 relativo ao INDEX 01, CPU base `$4000`, MPR2 `$80`.
`native-actions-r2/control-provenance.json` guarda os hashes e o MPR completo.
São as mesmas revisões de núcleo, BIOS, CUE e save da
[validação nativa anterior](stg1a-native-validation.md).

O replay confirma espada por 23 updates, projétil carregado por 23, rápido
por 7 e dash por 32. O campo de dano da arma vale 3 e 2 nos respectivos
projéteis. Isso não é um novo teste de colisão do projétil com inimigos.

## Correções e aceitação

O alvo anterior passou somente 167/204 quadros. Havia dois erros:

- A lista de sprites desenhava Valis antes do projétil. O PCE dá prioridade
  ao projétil, inclusive na sobreposição com braço/espada nos updates 5–8.
- A espada congelava velocidade e fração X. O original continua aplicando
  desaceleração e movimento; o ataque à esquerda expôs até três pixels de
  diferença e a animação de caminhada atrasada ao terminar o golpe.

`stage1a_state.c` publica a arma primeiro e mantém a desaceleração durante
o golpe. O piscar continua ocultando somente o corpo do jogador. A captura
nova passou 204/204 quadros para corpo, máscara da arma, posição/dano/vida
do projétil, bancos de VRAM, referência de vídeo PCE e vídeo GX convertido.
SAT aparece no vídeo seguinte em ambos; a origem vertical PCE é 3.

O comparador **não considera a cor da arma sem perdas**. Retém tanto a
diferença RGB nativa quanto a diferença após a conversão já declarada no
manifest dos assets. São 151 quadros inteiramente exatos em RGB nativo e
53 com projétil convertido; 7.405 pixels remapeados ao longo da sequência,
até 140 por quadro. Todos os índices 1–15 da paleta do jogador são usados.
Nenhuma perda foi removida do teste. Fundo e HUD não fazem parte desse aceite.

Imagem isolada: `build/pce_parity/native-actions-build-r1/native.cue`,
US/NTSC, 54 faixas de áudio. ISO SHA-256:
`bc49dba7473912bc854b43beda2e80c0e7dd935bef0a049929015714dfda1675`.
Os 25 arquivos ISO9660 conferem com `disc/`. Só `stage1a.mmd` mudou em
relação a `native-audio-r2`; SPX continua idêntico, 57.196 bytes, margem 148.

Relatórios em `native-actions-build-r1/`:

- `actions-native.json`: 204/204 após correção. A reprovação anterior está
  em `native-audio-r2/actions-baseline-comparison-r1.json`.
- `contact-native.json`: 46/46, 24 ocultos, 11.646 pixels opacos.
- `walk-native.json`: 4/4, 2.231 pixels opacos.
- `contact-audio.json`: RAM PCM íntegra e dois disparos, correlações com o
  filtro fixo GX 0,95734/0,95245 e erros de início −0,907/−0,658 ms.
- `contact-r1/trace.json`: contatos 2846/2936, HP 24→22→20, sem pausa.
- `dash20-r1/trace.json`: inimigo 20→17, jogador 24 HP e timer de dano zero.

Não foram repetidos CITY45000, coleta presente nem dash com HP inicial 2
nesta imagem. Seus últimos resultados continuam na imagem anterior.
Não se verificaram ataques aéreos/agachados, troca de direção durante o
golpe, todos os gates de carga, dash à esquerda junto à parede ou áudio
nativo da espada. A rota integral da STG1A e os demais atores continuam
pendentes. Nenhum desenvolvimento da STG2A foi feito.

## Reprodução

```powershell
$frames = @(0..205)
wsl -d Ubuntu-24.04 --cd /mnt/c/projetos/valis3-pce-genesis-port -- python3 tools/pce_input_oracle.py --core build/extracted/beetle-pce-libretro/mednafen_pce_libretro.so --bios-dir /mnt/c/projetos/mednafen-1.32.1-win64 --cue 'build/retail/Valis III (Japan).cue' --state build/pce_parity/input/room3-entry/frame-0030.state.gz --out build/pce_parity/native-actions-new --input '1=idle,25=II,26=idle,50=II,51=idle,95=run+down,96=idle,145=left,170=idle,175=II,176=idle' --frames 205 --save $frames --audio --cdda-volume 0
wsl -d Ubuntu-24.04 --cd /mnt/c/projetos/valis3-pce-genesis-port -- python3 tools/capture_stg1a_actions_target.py --core build/extracted/genesis-plus-gx/genesis_plus_gx_libretro.so --system build/extracted/mmd_probe --cue build/pce_parity/native-actions-build-r1/native.cue --artifacts build/pce_parity/native-actions-build-r1 --bram build/pce_parity/city-unaligned-r1/full-docker/scd_U.brm --source build/pce_parity/native-actions-new --output build/pce_parity/native-actions-build-r1/actions-new
py -3.13 tools/compare_stg1a_native_actions.py --source build/pce_parity/native-actions-new --target build/pce_parity/native-actions-build-r1/actions-new --assets build/pce_parity/native-player-assets-r1 --report build/pce_parity/native-actions-build-r1/actions-new.json
```

Cada captura GX exige uma pasta nova e copia o BRAM antes de alterar o
checkpoint. Os estados originais, BIOS, não rastreados e `dist/` foram
preservados. Não houve commit nem push nesta continuação.

O Docker ficou em Created, inclusive sem bind mounts. Os contêineres de
teste foram encerrados; não houve restart do serviço. O core GX funcionou
diretamente no WSL. Para manter o compilador original, a build usou um
export da imagem `megacd-build` em chroot, script
`build/pce_parity/build_native_actions_r1.sh`; o diretório de trabalho fica
em `/tmp/valis-native-actions-toolchain-r1`. O script recusa sobrescrita.
O log registra compilação completa e os símbolos estão em `build/` dentro
da pasta da imagem. A instalação alternativa de ferramentas Ubuntu foi
iniciada em paralelo, mas não foi usada nesta build.

## Limite esquerdo, direção e gates de carga — continuação de 11/12/2026

Imagem final desta etapa: `build/pce_parity/native-controls-build-r2/native.cue`.
A ISO tem SHA-256
`ba955adf6f01df83fc18ac1ef38f5d9d54525452afb26991a6a58c21a56ff107`.
Os 25 arquivos conferem byte a byte com `disc/`, incluindo entradas dos
módulos e sua presença na tabela do SPX. Somente `stage1a.mmd` mudou frente
à revisão r1. O SPX continua idêntico, 57.196 bytes e 148 livres. Não houve
alteração de linker, bancos gráficos, `dist/`, saves originais ou BIOS.

As novas capturas usam a mesma entrada `input/room3-entry/frame-0030.state.gz`,
Beetle PCE nativo, CDDA zero e todos os estados/vídeos até o quadro final:

| Fonte em `build/pce_parity/` | Quadros capturados | Entradas |
|---|---:|---|
| `native-left-dash-r1` | 85 | `1=left,2=idle,25=run+down,26=idle` |
| `native-turn-attack-r1` | 160 | `1=idle,25=II,26=idle,30=left,35=right,40=left,45=idle,75=right+II,76=idle,80=left,85=right,90=idle,125=left+II,126=idle` |
| `native-controls-edge-r1` | 205 | `1=right,2=idle,25=run+down,26=idle,99=II,100=idle,105=left,125=idle,150=right+II,151=right,177=idle` |
| `native-charge-gates-r1` | 110 | `1=idle,25=II,26=idle,50=run+down,51=idle,67=run+down,68=idle,69=run+down,70=idle,85=II,86=idle` |

A primeira captura confirmou X=16 a partir do update 32. O dash mantém
velocidade −24 contra a borda; a recuperação continua desacelerando sem
atravessá-la. O alvo anterior passava somente 31/84 quadros. Agora preserva
a fração durante o dash e a zera quando cruza a borda, como `$4D68..$4D84`.
A recarga recomeça no primeiro update após o dash: carga 42 no update 98,
ataque carregado de dano 3 no 99 da terceira sequência.

A segunda captura confirmou direção alterada durante a espada, sem
aceleração. O projétil conserva a direção em que foi lançado. Direção e II
no mesmo update também usam a direção nova para disparar. A aceleração
continua bloqueada no update em que a animação termina, pois o controle
original roda antes de limpar o flag. A imagem anterior passava 91/159.

O projétil esquerdo permanece ativo em X=−16 e é retirado em X=−18, conforme
`$62EA..$6316`. O comparador agora interpreta a coordenada Q4 como assinada,
retendo também o word bruto. O limite direito foi extraído da mesma rotina;
o descarte à direita com câmera rolando ainda não tem replay específico.
`RomProvenance` centraliza as novas coordenadas. Os relatórios `*-provenance.json`
da imagem conferem controle, limite e descarte com o disco retail: faixa 2,
INDEX 01 225, payload `[16,2064)`, overlay 32, MPR2/MPR3 `$80/$81`.

Os gates recusam RUN+DOWN com carga 25 e 42, aceitam com 43 e ignoram II
durante o dash. A primeira imagem desta etapa passava 107/109: faltava
agachar nos dois updates de rejeição. A revisão r2 usa o padrão nativo 656,
32×32 em `(−16,−40)`, já presente como asset 20. Não foi criado outro banco.

Relatórios finais da r2, com SAT e vídeo do quadro seguinte:

| Relatório | Geometria/timing/vídeo convertido | Quadros RGB nativos exatos | Pixels remapeados |
|---|---:|---:|---:|
| `left-dash.json` | 84/84 | 84 | 0 |
| `turn-attack.json` | 159/159 | 102 | 7.449 |
| `controls-edge.json` | 204/204 | 158 | 6.440 |
| `actions.json` (sequência anterior) | 204/204 | 151 | 7.405 |
| `charge-gates.json` | 109/109 | 86 | 3.220 |

Total: 760/760, com 581 quadros RGB nativos exatos e 24.514 pixels de arma
remapeados no conjunto, até 140 por quadro. Isso preserva a perda de cor
declarada; não é paridade integral de cena, áudio ou STG1A.

As rotas com e sem coleta repetem dano 46/46, 24 quadros ocultos e 11.646
pixels opacos; caminhada 4/4 e 2.231 pixels. O comparador de jogador antes
incluía 25 pixels do ícone de coleta por compartilhar a paleta 3; agora
seleciona os bancos do jogador, tiles `[837,1253)`. A reprovação original
permanece em `native-controls-build-r1/walk-native.json`. Não havia erro
nos pixels reais do corpo. Coleta no quadro 2577, contatos 2846/2936,
HP 24→22→20 e 90 updates entre contatos. Áudio de dano mantém correlações
com o filtro fixo GX 0,95734/0,95245 e erros −0,907/−0,658 ms.

Build reproduzível em `build/pce_parity/build_native_controls_r2.sh`, usando
o chroot original `/tmp/valis-native-actions-toolchain-r1`. Para outra imagem,
copiar o script e escolher outro destino; ele recusa sobrescrita.
`validate_native_controls_r2.py` registra os comandos, capturas, comparações
e regressões. Executá-lo com `py -3.13` no Windows: ele chama os núcleos no
WSL e os comparadores no Windows. Não há NumPy no Python Linux. A primeira
tentativa parou antes da comparação; a captura concluída foi preservada e
reutilizada. O log final é `native-controls-build-r2-validation-r3.log`.
O WSL teve duas falhas transitórias de conexão; `/bin/true` confirmou a
recuperação antes da nova tentativa. Nenhum serviço Docker foi reiniciado.

Continuam pendentes ataques aéreos/agachados, crouch à esquerda e em
movimento, entradas simultâneas e gates na saída do dash, áudio nativo da
espada, demais atores/itens e rota integral. Não houve desenvolvimento de
STG2A, commit ou push nesta continuação.

A bateria final terminou com exit 0, `validation-complete.json` e
`ALL CHECKS PASSED`. Dash com HP 2 e 20 terminou em 0 e 17, com jogador
em 24 HP e timer zero. CITY repetiu 45.000 quadros, capítulos 13–19, salas
0–6, dois confrontos, paletas, rolagem e os seis campos de inventário na
entrada seguinte. Nenhum teste/build ficou ativo. Contexto 60,44% antes
do fechamento do checkpoint; a continuação segue em uma nova conversa.

## Ataques agachados/aéreos e transições — continuação de 11/12/2026

O alvo passou a disparar no ar, usar os descritores nativos da espada
agachada/aérea e desenhar salto e queda com a armadura da área 4. A pose de
queda também conserva o deslocamento nativo de −9 pixels do pé. A colisão
de pouso acontece no update seguinte ao deslocamento que atinge o piso;
a velocidade vertical continua aumentando enquanto o deslocamento limita
a queda a 5 pixels por update.

`tools/pack_stg1a_native_postures.py` verifica as tabelas completas do banco
`$84` contra o disco e reconstrói dez descritores, IDs 6, 7 e 14–21. Cada
descritor confere com o SAT de execução nativa. Fonte: faixa 2, MODE1/2352,
INDEX 01 225, payload `[16,2064)`, tabelas no offset de payload `$96000`,
ponteiros de animação/quadros em `$A4A8/$A4F6`, banco temporariamente
mapeado por `$418A`. Os 16 KiB da armadura na VRAM `$A000..$DFFF` conferem
com o payload `$36000..$39FFF`. Os bytes de controle, salto e seleção de
pose também conferem, com MPR2/MPR3 `$80/$81` e overlay no setor 32.
Coordenadas novas estão centralizadas em `RomProvenance`.

O manifest `build/pce_parity/native-posture-assets-r1/manifest.json`
registra hashes, descritores observados, tempos e proveniência. O banco
novo ocupa 128 tiles, `[644,772)`, dentro da antiga reserva de 192 tiles
das quatro poses aproximadas. O tile vazio 836, caminhada `[837,997)`,
ações `[997,1253)`, itens `[1253,1281)`, Type 2 e tabelas VDP são preservados.
Não houve ampliação dos limites, alteração de linker ou nova conversão
da paleta do corpo. O comparador só inclui o banco novo quando recebe
`--posture-assets`, verifica seu hash e exige os bytes esperados na VRAM.

As animações de espada vêm da ROM: em pé, 4/4/3/12 updates por fase;
agachada e aérea, 6/3/4/10. Mudar de postura conserva a fase e seu contador,
sem decrementá-lo naquele update, conforme `$50B2..$50CC`. DOWN interrompe
a sustentação do salto mesmo com I segurado, conforme `$4982`. O flag
visual do salto só é limpo fora da espada em `$503F`: se o golpe termina
após o pouso, ainda há uma pose de salto no chão antes de idle/crouch.

Novas fontes nativas, todas com áudio CDDA zero e todos os estados/vídeos:

| Pasta em `build/pce_parity/` | Updates | Cobertura |
|---|---:|---|
| `native-postures-r1` | 145 | Espada agachada, salto, espada aérea, queda e pouso |
| `native-posture-switches-r1` | 180 | Espada à esquerda, troca de postura/direção, DOWN no ar, salto durante espada |
| `native-posture-edges-r1` | 180 | I+II simultâneos, DOWN+I, ataque rápido e término da espada após pouso |

Os scripts de entrada completos estão nos respectivos `trace.json`.
Entrada comum: `input/room3-entry/frame-0030.state.gz`. Cada comparação
usa o vídeo seguinte ao SAT, portanto verifica 144/179/179 updates.

Reprovações preservadas: `native-controls-build-r2/postures-baseline-r1.json`
passava 82/144; `native-postures-build-r1/posture-switches.json`, 140/179;
`native-postures-build-r2/posture-edges.json`, 177/179, errando somente
os updates 125 e 153. As duas primeiras imagens passaram nas regressões
de controles e contato; os resultados finais devem ser consultados na r3.

Build isolada da revisão final em
`build/pce_parity/native-postures-build-r3/native.cue`. Compilar com
`wsl -d Ubuntu-24.04 -u root -- sh build/pce_parity/build_native_postures_r3.sh`
a partir do checkout no WSL; o chroot requer root. A primeira tentativa
sem `-u root` foi recusada antes da compilação, sem reiniciar Docker.
O script recusa sobrescrita: duplicar com destino novo ao recompilar.
Para gerar os assets, usar `py -3.13 tools/pack_stg1a_native_postures.py
--source build/pce_parity/native-postures-r1 --output PASTA_NOVA
--emit-game-assets`. O validador Windows
`build/pce_parity/validate_native_postures_r3.py` chama os emuladores no WSL
e os comparadores no Python 3.13 Windows, que possui NumPy/Pillow.

Validação final r3 encerrada com exit 0, `ALL CHECKS PASSED` e
`validation-complete.json`. ISO SHA-256
`50dabe4fc6a4f68785ccae6cb4778fe9dcf78dac31def495714564611c2dd1d5`.
25 arquivos ISO9660 conferem; somente `stage1a.mmd` mudou frente à imagem
de controles. SPX idêntico, 57.196 bytes, margem 148.

| Replay na r3 | Updates aprovados | RGB nativo exato | Pixels remapeados |
|---|---:|---:|---:|
| `postures` | 144/144 | 98 | 6.440 |
| `posture-switches` | 179/179 | 134 | 5.108 |
| `posture-edges` | 179/179 | 119 | 8.324 |
| `left-dash` | 84/84 | 84 | 0 |
| `turn-attack` | 159/159 | 102 | 7.449 |
| `controls-edge` | 204/204 | 158 | 6.440 |
| `actions` | 204/204 | 151 | 7.405 |
| `charge-gates` | 109/109 | 86 | 3.220 |

Total 1.262/1.262, com 932 quadros RGB exatos e 44.386 pixels de arma
remapeados, até 140 por quadro. `actions-summary.json` agrega os oito
relatórios. Dano com/sem coleta passou 46/46 e caminhada 4/4 nas duas
rotas; áudio de contato, dash com inimigo HP 2/20 e CITY45000 passaram.
CITY visitou salas 0–6, venceu os dois confrontos e verificou a transferência
de inventário. Nenhum processo de build/teste ficou ativo.

Ainda pendem gates de RUN+DOWN no ar/saída do dash com II simultâneo,
áudio nativo da espada, limites com câmera rolando, ataques durante contato,
demais atores/itens e rota integral. Não afirmar paridade integral STG1A.
Handoff em `build/pce_parity/handoff-stg1a-native-postures-20261211.md`.

## Dash, II simultâneo e retomada do salto — 12/12/2026

O replay nativo confirmou três condições de controle que o alvo ainda
descumpria: RUN+DOWN não inicia dash no ar; um dash recusado por falta de
carga permite processar II no mesmo update; o primeiro update após os
32 de dash já aceita um novo II. O alvo agora segue essas condições.
No replay `dash-combos`, RUN+DOWN+II carregado inicia apenas o dash no
update 25; II dispara uma onda rápida no 57; RUN+DOWN+II sem carga dispara
no 90; a mesma combinação no ar dispara uma onda carregada no 136.
II no último update do segundo dash, 221, é ignorado; o novo II no 223
é aceito. Esses resultados são controles, não novos testes de dano em atores.

A ROM também distingue soltar I de soltar DOWN enquanto I continua
pressionado. O contador `$239B` começa em 18 e decresce durante a
sustentação. Soltar I o zera; DOWN com I mantido conserva seu valor.
Ao liberar DOWN, a velocidade volta a −5 mesmo que a queda já tenha
começado. Na captura longa, o update 77 tem velocidade +4/contador 14;
o 78 tem −5/13. A pose continua sendo a de queda porque o flag visual de
salto já foi limpo. O alvo passou a usar esse contador decrescente na
área 4. As demais salas conservam seu tratamento anterior.

Agachar em movimento também reinicia a animação de caminhada: no replay
`dash-air-gates`, o agachamento é no 107; a caminhada recomeça no 108 e
troca de quadro nos updates 116 e 124. Isso corrigiu três diferenças de
um update na recuperação do dash.

Os bytes de `$47C9..$48B9` e `$495F..$49D4` conferem com a faixa 2 retail,
INDEX 01 225, payload `[16,2064)`, overlay 32 e MPR2/MPR3 `$80/$81`.
Os pontos de entrada estão em `RomProvenance`: `PLAYER_DASH_AIR_GATE`,
`PLAYER_DASH_START` e `PLAYER_JUMP_SUSTAIN`. Os relatórios `*-provenance.json`
da imagem verificam cada estado inicial contra a ROM. Não houve mudança
de assets, bancos de VRAM, paletas, linker ou SPX nesta etapa.

Todas as fontes partem de `input/room3-entry/frame-0030.state.gz`, com
Beetle PCE, áudio capturado, CDDA zero e todos os estados de 0 ao final:

| Pasta em `build/pce_parity/` | Updates | Script |
|---|---:|---|
| `native-dash-air-gates-r1` | 180 | `1=idle,25=I,30=I+run+down,31=I,45=idle,75=run+down,76=idle,106=II,107=run+down+II,108=idle,150=II,151=idle` |
| `native-dash-combos-r1` | 250 | `1=idle,25=run+down+II,26=idle,57=II,58=idle,90=run+down+II,91=idle,135=I,136=I+run+down+II,137=I,150=idle,190=run+down+II,191=idle,221=II,222=idle,223=II,224=idle` |
| `native-jump-resume-r1` | 120 | `1=idle,25=I,30=idle,31=I,38=idle,65=I,70=I+down,72=I,85=idle` |
| `native-jump-resume-r2` | 150 | `1=idle,25=I,30=idle,31=I,38=idle,65=I,70=I+down,78=I,90=idle` |

As reprovações estão preservadas. `native-postures-build-r3` passou
78/179 e 90/249 nos dois primeiros replays. A primeira revisão dos gates
passou 140/179 e 217/249; a segunda passou os três casos curtos, mas
reprovou 33 updates na retomada depois do início da queda (116/149).
A revisão final corrigiu essa retomada e passou 149/149 no teste específico.
As imagens intermediárias receberam somente os testes necessários às
correções; a bateria completa foi reservada à revisão final.

Imagem isolada final: `build/pce_parity/native-dash-gates-build-r3/native.cue`.
Build: `build/pce_parity/build_native_dash_gates_r3.sh`, executado no WSL
Ubuntu-24.04 com `-u root` e o chroot original. O script recusa sobrescrita;
duplicar com um destino novo para recompilar. A montagem usa
`tools/mcd_make_disc.py` e 54 WAVs ligados à imagem anterior, com hashes
verificados pelo builder. Comparações usam Python 3.13 Windows; capturas
usam os núcleos no WSL. O validador local é
`build/pce_parity/validate_native_dash_gates_r3.py`; `--focused` executa
somente a retomada longa, sem essa opção executa a regressão completa.

Para reproduzir cada captura, usar o comando de PCE da seção Reprodução
com o script e a quantidade da tabela, salvando todos os updates. Executar
`capture_stg1a_actions_target.py` com a imagem final e uma pasta nova;
comparar com `compare_stg1a_native_actions.py --assets
build/pce_parity/native-player-assets-r1 --posture-assets
build/pce_parity/native-posture-assets-r1`. Cada captura GX copia seu BRAM.

A bateria final terminou com exit 0, `ALL CHECKS PASSED` e
`validation-complete.json`. Os doze replays passaram **1.958/1.958 updates**,
dos quais 1.561 são exatos em RGB nativo. Os demais conservam a perda já
declarada: 53.766 pixels de arma remapeados, até 140 por quadro. Os quatro
replays novos passaram 179/179, 249/249, 119/119 e 149/149.

Contato com/sem coleta passou 46/46 poses, incluindo 24 ocultas e 11.646
pixels opacos; caminhada passou 4/4 e 2.231 pixels nas duas rotas. O áudio
de contato passou com preload e retrigger íntegros. Dash com inimigo HP 2
e 20 terminou em 0 e 17, mantendo jogador em 24 HP e timer de dano zero.
CITY passou 45.000 quadros, salas 0–6, dois confrontos, travessia, paletas,
rolagem e transferência de inventário. É regressão da campanha existente;
não houve desenvolvimento STG2A.

ISO SHA-256 `91ce06060c336be95afc8a67c8dd76463c95e7e5e4c88f821580b16de49f1057`.
Os 25 arquivos ISO9660 conferem. Apenas `stage1a.mmd` mudou frente à imagem
de posturas r3; SPX permanece idêntico, 57.196 bytes e margem 148. O resumo
publicável está em [evidência JSON](evidence/stg1a-native-actions-2026-12-12.json),
com hashes e referências aos relatórios locais. `py_compile` das ferramentas
e `git diff --check` passaram. Nenhum teste/build ficou ativo.

Por pedido do usuário, a execução foi encerrada após esta validação para
publicar o checkpoint no Git. Permanecem pendentes áudio nativo da espada,
limite direito com câmera rolando, ataques durante contato, demais atores e
itens e a rota integral. Não há aceite de paridade integral STG1A nem de
cores de arma sem perdas. Capturas, BIOS, saves e `dist/` foram preservados.
