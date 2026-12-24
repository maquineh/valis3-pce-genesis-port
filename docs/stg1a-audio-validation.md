# STG1A: carga e disparo dos efeitos PCM — 11/12/2026

O banco de efeitos agora é carregado na inicialização do SPX, antes de
receber comandos dos módulos. A STG1A retomada por CONTINUE não inicia
`CMD_REPEAT_CDDA`; por isso, a carga antecipada que existia nesse comando
não atendia essa entrada. O primeiro `CMD_PLAY_SFX` transferia 12.288 bytes
durante o gameplay e bloqueava o Main CPU. O protocolo síncrono de duas
fases continua intacto, inclusive para carregamento e checkpoint.

O disparo também precisava desligar o canal 2 antes de escrever `PCM_ST`.
No núcleo Genesis Plus GX, `pcm_write()` só recarrega o endereço quando o
canal está desligado. Antes, o primeiro impacto partia do endereço deixado
pelo boot e o segundo permanecia no loop silencioso. O driver agora escreve
`0xFE` em `PCM_CDISABLE`, configura o efeito e escreve `0xFC` para tocar.
O canal 1, usado pela voz, permanece habilitado durante esse procedimento.

## Evidências e limites

Imagem US/NTSC em `build/pce_parity/audio-preload-r1/audio.cue`, com 54
faixas de áudio. SHA-256 da ISO:
`12693cf7cc2c8374f18aa81da0c38229feb42dd2ecb29c90954e71b17af50258`.
Os 25 arquivos ISO9660 conferem byte a byte com `audio-preload-r1/disc/`.
Símbolos e listagem SPX estão em `audio-preload-r1/build/`.

Genesis Plus GX com BIOS US, 59,923 Hz, mesmo BRAM isolado e mesma rota de
[verificação de dano](stg1a-damage-validation.md): RIGHT 141, LEFT 39 e
neutro até o segundo contato. O comparador de áudio verifica o banco na
RAM PCM, endereço de reprodução, pitch, loop e o WAV efetivamente capturado.

| Verificação | Imagem anterior | Imagem corrigida |
|---|---|---|
| Banco pronto antes da rota | Não | Sim |
| Primeiro contato / HP residente | Quadro 2843 / 2845 | Ambos em 2843 |
| Segundo contato | 2936 | 2933 |
| Quadros entre contatos | 93 para 90 updates | 90 para 90 updates |
| Coleta presente, RIGHT 141 | Inimigo não nasce | Coleta em 2574, inimigo nasce e causa os dois contatos |
| Primeiro impacto: correlação com o efeito convertido | 0,118 | 0,950 |
| Segundo impacto | Silêncio | Correlação 0,951 |
| Coleta: correlação com o efeito convertido | Disparo incorreto | 0,944 |
| Poses e pixels opacos do jogador | Correção de VRAM anterior preservada | 46/46 poses, 23.052/23.052 pixels, com e sem coleta |

As amostras existentes de `city_sfx.bin` foram preservadas. Seu empacotador
usa capturas PCE para ataques/impactos e uma captura Genesis para salto;
o efeito de coleta reutiliza o de magia. A correlação acima mede reprodução
desse banco convertido, não identidade nem timing dos efeitos nativos PCE.
O comparador procura a posição do som dentro de uma janela próxima ao
evento e aceita correlação mínima de 0,85. O início medido ficou cerca de
1,0–1,2 ms após o começo estimado do quadro do evento.

As capturas anteriores estão em `audio-baseline-contact/` e
`audio-baseline-pickup/`. A checagem temporal falha nas duas; o comparador
de áudio também rejeita o primeiro impacto e o segundo silencioso.
`audio-preload-r1/contact/` e `pickup/` são as primeiras capturas corrigidas:
áudio e imagem passaram, mas a primeira asserção de updates incluía bytes
anteriores à inicialização da fase. A ferramenta passou a verificar a
continuidade somente depois do início da rota, no quadro 2527.

Aceitação final em `audio-preload-r1/contact-r2/` e `pickup-r2/`: as duas
execuções passaram a asserção estrita de timing. Os relatórios irmãos
`contact-r2-audio.json`, `pickup-r2-audio.json`, `contact-r2-damage.json` e
`pickup-r2-damage.json` também passaram. O sprite do update PCE 318 aparece
agora no vídeo 2845; o update 363, no vídeo 2890. A publicação do SAT ainda
fica um quadro depois do update de RAM.

Regressões na mesma ISO: `dash/` confirmou HP 2→0 do inimigo; `dash20/`
confirmou 20→17, sem dano ao jogador nos dois casos. `city/` completou
45.000 quadros com os filmes, salas 0–6, dois confrontos, paleta e rolagem
verificadas e os seis campos do inventário preservados na entrada de
STG2A. Os logs ficam junto das pastas; `city/handoff.json`, `story.json` e
`visual-checks.json` registram a travessia. Esses testes exercitam leitura
de CONTINUE, gravação de checkpoint e carregamento de módulos. Não medem
independentemente a qualidade ou a identidade da voz de CITY.

O oráculo PCE ainda usa o save estático `states/*stg1a.mc1`, VBlank
sintético e três chamadas PSG ignoradas. A correção remove a pausa medida
no alvo; falta comparar áudio e timing de gameplay nativo do PCE. A posição
do item de campanha em x=112, os demais atores e a rota integral também
continuam sem validação completa. Não há conclusão de paridade da STG1A.

## Reprodução

Compilação isolada registrada em `build/pce_parity/build_audio.sh`:
`make clean` e `make all REGION=US VIDEO=NTSC` em uma cópia de `game/`, com
a imagem Docker local `megacd-build`. O script recusa sobrescrever a pasta
validada; para repetir, usar outro nome de saída. `dist/` é preservado.

Usar as montagens Docker descritas na verificação de dano e executar:

```text
python3 /port/tools/capture_stg1a_damage_target.py
  --core /port/gx.so --system /bios
  --cue /audit/audio-preload-r1/audio.cue --artifacts /audit/audio-preload-r1
  --bram /audit/city-unaligned-r1/full-docker/scd_U.brm
  --output /audit/audio-preload-r1/contact-new --audio --strict-timing
```

Repetir em pasta nova com `--pickup-present`. Para comparar os relatórios
no Windows, usar Python 3.13 com NumPy e Pillow:

```powershell
py -3.13 tools/compare_stg1a_audio.py --target build/pce_parity/audio-preload-r1/contact-new --report build/pce_parity/audio-preload-r1/contact-new-audio.json
py -3.13 tools/compare_stg1a_damage.py --source build/pce_parity/damage-source-r2 --target build/pce_parity/audio-preload-r1/contact-new --report build/pce_parity/audio-preload-r1/contact-new-damage.json
```

`--audio` acrescenta o WAV e a decodificação dos registradores do núcleo
local GX 1.7.6. O parser rejeita layout ou assinatura não reconhecidos.
`--strict-timing` verifica os 90 quadros entre contatos e a continuidade do
inimigo durante a rota. O teste continua exigindo HP 24→22→20 e spawn mesmo
com a coleta presente. Para dash, usar `--dash`; a variante `--enemy-hp 20`
altera apenas a RAM isolada do inimigo para medir o dano sem saturação.
