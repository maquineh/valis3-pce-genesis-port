# Fase 1 e início da costa

## Checklist da fase 1

- [x] Rua, encontro, queda, telhados, chefe e resgate no Genesis Plus GX. Na rodada T44, os picos foram 49 cores em NTSC e 51 em PAL. Na luta com magia foram 43 e 44, respectivamente. A rota automatizada repõe MP e magias para exercitar o efeito.
- [x] Regressões anteriores T40–T43 de tempo do resgate, retorno dos besouros, coleta, colisões e intervalo entre ataques.
- [x] Lutas individuais no port NTSC sem magia na T43. Cham venceu em 26 acertos e Valna em 40.
- [ ] Repetir as lutas individuais em PAL e medir os mesmos ataques no PC Engine. Os números acima descrevem o port.
- [ ] Revisão em hardware real de som, entrada e estabilidade da imagem. A distribuição continua na T39.

## Fase 2 — referências e diferenças

| Trecho do vídeo | Observação | Ação no port |
|---|---|---|
| [13min16](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=796s) | Yuko à esquerda do soldado ferido, de verde. O diálogo informa a captura de Valna. | Inserir encontro e fala em inglês antes de ativar patrulhas. |
| [13min31](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=811s) | Item verde perto da personagem. | Medir posição e momento da coleta. |
| [13min37](https://www.youtube.com/watch?v=ig4Rs-nOp78&t=817s) | Cham usa o chicote. Há clarão branco no inimigo, estrela vermelha, borda de penhasco e ilhas ao fundo. | Validar troca, alcance, reação e vão antes de expandir a rota. |

A costa atual cobre 1.024 px. O piso contínuo com rampa ainda é provisório. O desenho usa Yuko em quadros de 64 × 48 e repete um inimigo de 48 × 64 sem ciclo de caminhada. Faltam as poses do soldado, a troca para Cham e a revisão dos retratos. Comparar o contraste das silhuetas sobre o mar e a grama durante o clarão.

O plano A contém o penhasco. O plano B repete uma faixa de mar e rochas dos estados locais do PC Engine. A janela superior mantém os 40 px do painel fixos. A velocidade de metade do deslocamento da câmera é experimental. Para calibrar, acompanhar a mesma rocha e a mesma borda em vários quadros do vídeo. O horizonte montanhoso ainda não foi separado.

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
