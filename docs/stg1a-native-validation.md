# STG1A: contato nativo e armadura — 11/12/2026

A rota de contato foi executada no Beetle PCE com o disco original e a
System Card, sem VBlank sintético nem skips de PSG. Os 407 quadros têm as
mesmas posições X/Y, HP e temporizador de dano do oráculo sintético anterior.
O PCE perde HP 24→22→20 nos quadros 317 e 407. Isso confirma esses quatro
campos nessa rota; não estabelece paridade integral ou execução contínua
da fase desde o boot.

O núcleo existente funciona no WSL `Ubuntu-24.04`, glibc 2.39. Não foi
recompilado nem alterado. O problema anterior era a ABI do `megacd-build`.

- Núcleo: commit `974fe085a9842be2069afc95beaf469a90e9ae44`, SHA-256
  `4b607c9ee25d8452ef9b87f93737d669f1d9d86a4fc69a3785c62208057f9341`.
- BIOS: SHA-256 `e11527b3b96ce112a037138988ca72fd117a6b0779c2480d9e03eaebece3d9ce`.
- CUE: `build/retail/Valis III (Japan).cue`, SHA-256
  `e1cfbaa1225e9e9e28f7804178176055d1af0ee0f21372bced68dcdfbadc7523`.
- Entrada: `input/room3-entry/frame-0030.state.gz`, hash descomprimido
  `696d19a1d27f90a3ca0895759264eab22dcaf0acf953edfb863105750848a726`.
- Capturas: `build/pce_parity/native-audio-probe-r2/` (407 quadros) e
  `native-contact-r1/` (450 quadros, incluindo a cauda do segundo efeito).
  WAV, RAM, SAT, estados e vídeo PPM estão nessas pastas. CDDA em zero.

`tools/verify_stg1a_native_source.py` verifica quatro elos: o mc1 original
do projeto → `hud-source` quadro 840 → `room1-script/end` →
`room2-script/end` → `room3-entry` quadro 30. Confere o hash de cada entrada,
oito campos importados e os endpoints RAM/SAT dos traces. O relatório
`native-source-chain.json` passou. Não foi reexecutada toda essa cadeia.
A importação remove o preview RGB e renomeia INP0..4 para JOY0..4. O mc1
novo do Mednafen não foi usado.

## Diferenças descobertas

O banco estático original contém o vestido anterior à transformação.
Na área 4 nativa, Yuko usa armadura. O SAT aponta para os mesmos padrões,
mas VRAM e VCE já contêm outros pixels e cores. O alvo ainda usava o banco
anterior para caminhada e dano. A comparação sintética 46/46 não detectava
esse erro, pois partia do mesmo banco antigo.

Além disso, a rotina `$5161` lê o temporizador `$24EB`, depois `$22D0 & 2`,
para decidir se desenha o jogador. O piscar continua durante as poses de
dano e alterna a cada dois quadros. O alvo suprimia o piscar durante as
46 poses e usava o bit 2 do temporizador depois delas. Os 13 bytes da rotina
foram comparados diretamente à faixa 2, INDEX 01 no setor 225 do BIN retail,
MODE1/2352, payload `[16,2064)`,
overlay no setor 32 relativo ao INDEX 01, offset de overlay `$1161`,
CPU `$5161`, MPR2 `$80`. A entrada gravada da área 4 tem `$22D0=4`;
após os 30 quadros neutros, vale 34.

O vídeo nativo usa o SAT do quadro anterior: por exemplo, o SAT salvo em
320 aparece no vídeo 321. A sequência nativa 319–320 não exibe Yuko;
321–322 exibe. A folha `native-contact-r1/native-hurt-sheet.png` mostra
essa alternância e a armadura. O alvo também publica o SAT no quadro seguinte.
É necessário conferir a fase global ao comparar um CONTINUE com um save
nativo; o checkpoint de campanha não guarda o contador PCE.

O som de impacto atual também difere do nativo. A correlação exploratória
do banco convertido contra o primeiro impacto nativo foi apenas 0,138.
O WAV nativo tem atividade forte a partir do quadro 318. A implementação
descrita abaixo acrescenta esse som ao alvo. A correlação anterior de aproximadamente
0,95 confirmava reprodução do banco convertido, não identidade com o PCE.

## Armadura e piscar validados no Sega CD

`tools/pack_stg1a_native_player.py` gerou 160 tiles de caminhada da área 4,
256 tiles de ação e a linha de paleta do jogador a partir do estado nativo.
O relatório está em `native-player-assets-r1/manifest.json`. As cores dos
sprites do jogador são exatas na conversão para três bits; 140 pixels dos
sprites de arma exigem remapeamento para a linha do jogador. O objeto estático
da área mantém sua conversão anterior. A geometria e o timing de ataque/dash
permanecem baseados nos traces anteriores e precisam de aceitação nativa.

O carregamento da área 4 agora usa um banco de caminhada separado. A área 2
mantém o banco anterior. O código também ganhou um contador visual que avança
por update, com o bit e a ordem de teste da rotina nativa. CONTINUE reinicia
essa fase. `capture_stg1a_damage_target.py` registra o contador e a visibilidade,
e aceita `--route-start` para alinhar a fase do replay. Dash exige o padrão 2527.

As alterações foram compiladas em `native-player-r1/native.cue` e depois
revalidadas com o áudio novo em `native-audio-r2/native.cue`. O novo
`compare_stg1a_native_player.py` lê os estados nativos PCE e os estados GX,
confere a máscara RGBA inteira, a linha de paleta, os bancos de ação/caminhada
e a reserva dos itens. Também confere os pixels opacos nos vídeos dos dois
emuladores. Os fundos não são comparados. Nos quadros ocultos, a máscara SAT
e o contador são a evidência de invisibilidade; não se afirma igualdade do fundo.

O callback PCE é 256×243: sua origem vertical correspondente ao alvo fica
na linha 3. O SAT do update i aparece no vídeo i+1 nos dois emuladores.
O CONTINUE reinicia o contador; com `--route-start 2527` a fase diferiu em
um update. O replay com início em 2530 alinha os dois bits baixos. O jogo
continua usando o contador global independente, sem ajuste pelo timer de dano.

- Dano: 46/46 quadros, 24 ocultos e 11.646 pixels opacos exatos nos 22 visíveis.
- Caminhada/parada: updates 1, 47, 141 e 180; 4/4 e 2.231 pixels exatos.
- A rota com a coleta presente repete 46/46; HP 24→22→20, contatos em
  2846/2936 e coleta em 2577, sem pausa no contador do inimigo.
- `native-contact-r2/` repetiu os 450 quadros PCE. RAM, SAT e WAV são
  idênticos a `native-contact-r1/`; foram acrescentados vídeos de caminhada.
- A cadeia de saves foi verificada novamente em `native-source-chain-r2.json`.

Relatórios finais em `native-audio-r2/{contact-native,pickup-native,walk-native}.json`
e folhas PNG de mesmo nome. O comparador sintético antigo continua preservado
para os resultados históricos, mas não aceita a armadura nova.

## Som nativo de dano e banco compactado

`pack_stg1a_native_audio.py` extrai as amostras 233718..249856 do WAV nativo,
com silêncio antes e depois do efeito e CDDA zero. O contato ocorre no update
317, e o áudio começa no 318: 18,390 ms desde o início do quadro do contato.
O segundo contato produz 18,481 ms. Não foi subtraída música nem criado um
efeito sintético. O ID 4 é acionado um update após o jogador perder HP; o
impacto do inimigo e os quatro efeitos anteriores mantêm seus dados e IDs.

A conversão usa média estéreo, filtro Kaiser de 129 coeficientes, redução
44.100→11.025 Hz e sete bits de magnitude. São 4.035 amostras no offset
12.288, com loop silencioso em 16.323. A diferença pequena entre os canais
nativos não é preservada (correlação estéreo 0,99935); o empacotador registra
isso, a normalização de amplitude e a correlação de conversão de 0,99576.
Manifest em `native-audio-assets-r2/manifest.json`.

O banco cru de 16 KiB não coube no SPX: `native-audio-r1-build.log` registra
a sobreposição com BSS. Agora `city_sfx_packed.bin` contém 12.825 bytes de
Huffman canônico sobre XOR entre bytes. O SPX expande diretamente para PCM
durante o boot. A reconstrução Python e os 16 KiB da RAM PCM real conferem
integralmente. O prefixo anterior de 12.288 bytes permanece idêntico.
`pack_city_sfx.py` também gera o formato novo. O SPX final ocupa 57.196 bytes,
com 148 bytes até o limite de 0xE000; o linker continua protegendo esse limite.
Nesta execução, o banco foi gerado pela ferramenta incremental, preservando
o prefixo verificado. A regeneração dos quatro efeitos antigos não foi
executada: faltam as capturas `build/sfx/` e SciPy nesse Python. Os arquivos
compactado e cru necessários à compilação estão em `game/res/audio/`.

Os replays com e sem coleta passaram preload, novo disparo e tempo entre
contatos. A correlação bruta do WAV GX com os dois efeitos PCE foi 0,90726
e 0,89960. O comparador inicial rejeitou o segundo ao exigir 0,90 bruto.
Foi identificada a rejeição de DC adicional do GX em
`core/sound/blip_buf.c`, `bass_shift=9`: integrador com coeficiente 1/512.
Aplicando esse filtro fixo à referência, sem ajuste estimado dos parâmetros,
as correlações são 0,95734 e 0,95245. O relatório retém ambas as métricas;
isso não significa áudio idêntico sem perdas. O teste exige 0,90 na referência
PCM e até 2 ms de diferença de início; medidos −0,907 e −0,658 ms.

`contact-audio-r2.json` e `pickup-audio-r2.json` são os relatórios finais.
Os arquivos sem `-r2` preservam a reprovação anterior ao modelo do filtro.
O áudio antigo foi testado com o mesmo comparador atualizado e reprovou:
`native-player-r1/legacy-audio-vs-native-r2.json`.

## Imagem e regressões

Imagem de teste: `build/pce_parity/native-audio-r2/native.cue`, US/NTSC,
54 faixas de áudio. SHA-256 da ISO:
`2116add3d487bedf966ca4d38bd1a2c29331f1ba06845cfc7056f3bdb02da953`.
Os 25 arquivos ISO9660 conferem com os módulos, conforme `iso-validation.json`.
`dist/`, saves, BIOS e arquivos preexistentes permanecem preservados.

CITY completou 45.000 quadros, capítulos 13–19, salas 0–6, dois confrontos,
paleta, rolagem e os seis campos transferidos ao módulo seguinte. Evidências
em `native-audio-r2/city/` e `city.log`. É a regressão da campanha CITY;
não é uma travessia nativa contínua de toda a STG1A, nem uma nova avaliação
da identidade da voz.

As primeiras execuções `dash/` e `dash20/` chegaram corretamente a 2→0 e
20→17, com jogador em 24 HP, mas a asserção incluía Word RAM antes de a fase
estar inicializada (2350–2394). O teste foi corrigido para verificar toda a
rota a partir de 2527, como já fazia a checagem de continuidade do contato.
As repetições finais `dash-r2/` e `dash20-r2/` passaram: inimigo 2→0 e
20→17, jogador em 24 HP e temporizador de dano zero durante toda a rota.

## Reprodução da captura nativa

```powershell
$frames = @(0, 1, 47, 141, 180, 316) + @(317..364) + @(407, 408)
wsl -d Ubuntu-24.04 --cd /mnt/c/projetos/valis3-pce-genesis-port -- python3 tools/pce_input_oracle.py --core build/extracted/beetle-pce-libretro/mednafen_pce_libretro.so --bios-dir /mnt/c/projetos/mednafen-1.32.1-win64 --cue 'build/retail/Valis III (Japan).cue' --state build/pce_parity/input/room3-entry/frame-0030.state.gz --out build/pce_parity/native-contact-new --input '1=right,142=left,181=idle' --frames 450 --save $frames --audio --cdda-volume 0
py -3.13 tools/verify_stg1a_native_source.py --report build/pce_parity/native-source-chain-new.json
py -3.13 tools/pack_stg1a_native_player.py --state build/pce_parity/native-contact-r1/frame-0000.state.gz --output build/pce_parity/native-player-assets-new --emit-game-assets
```

Para reconstruir o áudio, usar `py -3.13 tools/pack_stg1a_native_audio.py
--source build/pce_parity/native-contact-r1 --output <pasta-nova>
--emit-game-assets`. A compilação isolada está em
`build/pce_parity/build_native_audio_r2.sh`; duplicar com outro destino,
pois ele recusa sobrescrever sua saída. Usar as montagens Docker da
[validação de dano](stg1a-damage-validation.md) e montar a imagem com
`tools/mcd_make_disc.py <valis3.iso> <prefixo-novo> all`.

Na captura GX, usar `--audio --strict-timing --route-start 2530` e, para as
quatro poses adicionais, `--save-route-updates 1 47 141 180`. Repetir em
outra pasta com `--pickup-present`. Dash mantém início 2527 e usa `--dash`,
opcionalmente `--enemy-hp 20` para o teste sem saturação.

```powershell
py -3.13 tools/compare_stg1a_native_player.py --source build/pce_parity/native-contact-r1 --target build/pce_parity/native-audio-r2/contact --assets build/pce_parity/native-player-assets-r1 --report build/pce_parity/native-audio-r2/recheck-player.json
py -3.13 tools/compare_stg1a_native_player.py --source build/pce_parity/native-contact-r2 --target build/pce_parity/native-audio-r2/contact --assets build/pce_parity/native-player-assets-r1 --report build/pce_parity/native-audio-r2/recheck-walk.json --updates 1 47 141 180
py -3.13 tools/compare_stg1a_audio.py --target build/pce_parity/native-audio-r2/contact --native-source build/pce_parity/native-contact-r1 --native-assets build/pce_parity/native-audio-assets-r2 --report build/pce_parity/native-audio-r2/recheck-audio.json
```

Próximo passo: comparar ataque/dash com novos replays nativos PCE. A geometria
dessas ações ainda vem do trace anterior, e 140 pixels de armas sofreram
remapeamento de cor. Continuam pendentes os demais atores, itens e a rota
integral da STG1A. Não avançar o desenvolvimento de STG2A.

Continuação: a [validação de ações nativas](stg1a-native-actions.md) registra
1.958 updates em doze replays, incluindo ataques em pé/agachados/aéreos,
dash à esquerda e à direita, II simultâneo e sustentação do salto,
além das correções de prioridade do projétil e desaceleração durante a espada.
O remapeamento de cores permanece medido e explícito.
