# Formato de sprites do Genesis, PC Engine e Sega CD

A entrada `Valis III (Japan).md` é uma ROM de Mega Drive de 1.048.576 bytes. O cabeçalho tem a identificação `GM T-49023 -01`. O checksum calculado sobre os words a partir de `$0200` foi `$83D2`, igual ao cabeçalho. O SHA-256 está no [arquivo de medições](../build/sprite-format-audit-20261203/sat-metrics.json).

## Comparação das capturas

Li as entradas SAT em 2.000 estados já existentes do Genesis Plus GX 1.7.6, em quatro trechos da cidade, e em oito saves do Mednafen. Os 46 estados do Genesis com display desligado ficaram fora dos picos. Todos os estados do Genesis usavam o VDP em H32 sem entrelaçamento. A cadeia SAT começava na entrada 0 e terminou corretamente em todos os 1.954 estados com display ligado.

Cada medida inclui os retângulos SAT que cruzam um viewport de 256×224. A largura por linha é a soma das larguras completas dessas peças. Prioridade, transparência e o recorte lateral do rasterizador podem reduzir o que aparece na imagem. As duas amostras cobrem trechos distintos dos jogos.

| Origem | Estados medidos | Maior número de peças por quadro | Maior número de peças por linha | Maior soma de largura por linha | Paletas referenciadas |
| --- | ---: | ---: | ---: | ---: | --- |
| Genesis, `city-genesis` | 454 | 14 | 6 | 128 px | 0, 1 |
| Genesis, `city-late5` | 750 | 22 | 10 | 256 px | 0, 1, 2 |
| Genesis, `city-late7` | 375 | 17 | 8 | 192 px | 0, 1, 2 |
| Genesis, `city-boss` | 375 | 24 | 11 | 168 px | 0, 1 |
| PC Engine, `states/*.mc*` | 8 | 14 | 5 | 112 px | 0, 1, 2, 3, 4, 5, 7 |

Em `city-late5`, a soma de larguras atingiu os 256 pontos do H32. O pico de entradas no trecho foi de dez peças por linha. Para acrescentar itens e efeitos, é preciso medir o total de pixels de sprite por linha junto com a contagem de entradas. O limite do H40 é de 80 entradas por quadro, 20 por linha e 320 pontos por linha. [Manual da Sega, seção Sprite](https://nemesis.hacking-cult.org/MegaDrive/Documentation/GenesisSoftwareManual.pdf)

No Genesis apareceram peças de 8×8 a 32×32, inclusive 24×16 e 24×32. Os saves do PC Engine incluíram peças de 16×64 e 32×64, que exigem ao menos duas peças verticais no Mega Drive. Um sprite do VDC de 32 pixels de largura ocupa duas células de 16 no orçamento de linha, portanto o número de retângulos PCE da tabela é uma contagem de entradas SAT. [Implementação do HuC6270 no MAME](https://github.com/mamedev/mame/blob/master/src/devices/video/huc6270.cpp)

## Cobertura por classe

| Classe | Evidência no projeto e adaptação correspondente |
| --- | --- |
| Inimigos e chefes | As capturas Genesis documentadas cobrem os inimigos dos telhados e o chefe da cidade. Do lado PCE, há referências para a patrulha de STG3A e o chefe de STG2C. O vínculo entre a tabela SAT e cada inimigo vem do contexto da cena. Recomponha a pose com offsets assinados a partir da âncora do ator. Guarde as caixas de colisão junto da lógica do inimigo. [Cidade](city-continuation.md) · [STG2C](stage2-comparison.md) · [Patrulha de STG3A](../game/src/stage3a_state.c) |
| Itens e power-ups | A cidade tem cura, cristais de MP, potência e velocidade de recarga independentes, vidas extras e três elementos equipáveis. Os ícones e locais de coleta foram feitos para esta versão. O levantamento confirmou a equivalência por efeito e registrou a divergência de rótulos S/B Magic. [Itens da cidade](../game/src/city_items.h) · [Correspondência entre versões e teste](item-power-up-comparison.md) |
| Projéteis e efeitos | A documentação identifica projéteis no chefe da cidade e uma chama de 16×16 em STG2C. Uma peça pequena pode compartilhar a linha de paleta da sala quando há índices livres. Considere também o período ativo do efeito e a ordem na SAT, especialmente quando ele se sobrepõe ao ator. [Cidade](city-continuation.md) · [STG2C](stage2-comparison.md) |

## Formato que o Sega CD consome

1. Os sprites do PCE usam células planares de 16×16 a 4 bpp, de 128 bytes. Uma entrada da SAT referencia o padrão, a paleta e os atributos de orientação. O VDC seleciona uma das 16 paletas de sprite separadas das paletas de fundo. Em particular, a amostra de STG3A `.mc4` referenciou cinco paletas de sprite simultâneas. No Mega Drive, fundos e sprites compartilham quatro linhas de 16 entradas. O índice 0 dá transparência ao sprite. [Implementação do VDC](https://github.com/mamedev/mame/blob/master/src/devices/video/huc6270.cpp) · [Paletas do projeto](palette-sharing.md)
2. No Mega Drive, cada tile de 8×8 ocupa 32 bytes. Cada byte contém dois índices de cor, com o primeiro pixel no nibble alto. Dentro da peça de até 4×4 tiles, a ordem é de cima para baixo em cada coluna, avançando então para a coluna seguinte. Isso se aplica tanto ao modo H32 da cidade quanto ao H40 PAL de STG1A. [Ordem de padrões no Genesis Plus GX](https://github.com/ekeeke/Genesis-Plus-GX/blob/master/core/vdp_render.c) · [Modos do projeto](hardware-limits.md)
3. A SAT do Genesis contém `Y`, `tamanho/link`, `atributos` e `X`. As posições usam viés de 128. O word de atributos reserva bits 0–10 para o tile, 11 para espelhamento horizontal, 12 para vertical, 13–14 para paleta e 15 para prioridade. O link aponta para a próxima entrada, com 0 marcando o fim da cadeia. A tabela de sprites reside na VRAM do Mega Drive. O Mega CD pode carregar os dados do disco para Word RAM antes da transferência por DMA ao VDP. [Manual da Sega](https://nemesis.hacking-cult.org/MegaDrive/Documentation/GenesisSoftwareManual.pdf) · [Carregamento no projeto](../game/src/city.c)
4. No código da cidade, a tabela de poses começa com offsets `u16` em bytes relativos ao início da tabela. Cada pose começa com uma contagem `u16`, seguida de registros big-endian `s16 x, s16 y, u16 atributos, u16 forma`. A forma é `((largura_em_tiles - 1) << 2) | (altura_em_tiles - 1)`. O runtime converte os offsets para coordenadas SAT e, no espelhamento horizontal, move cada peça por `-x - largura` além de alternar seu flag. Na jogabilidade da cidade, o renderizador força a prioridade para primeiro plano. A duração da pose, o estado do objeto e os gatilhos de coleta ficam no código da cena. [Renderizador da cidade](../game/src/city.c)

Em VRAM, 2.048 é o número de índices endereçáveis, com parte do espaço reservada para as tabelas da cena. Use o primeiro endereço reservado como limite exclusivo do banco. O total de 1.797 padrões do checkpoint da área 2 precisa ser comparado com o mapa VRAM efetivo dessa cena antes de acrescentar outro banco.

## Empacotamento de arte própria

O [empacotador](../tools/pack_indexed_metasprites.py) usa Pillow e NumPy no ambiente das ferramentas gráficas do projeto. Ele recebe PNGs com índices 0–15 já alinhados à CRAM da cena. A linha de paleta é selecionada por pose. O programa preenche as bordas com transparência até múltiplos de oito, divide cada pose em peças de até 32×32, omite peças vazias e reaproveita blocos idênticos. Ele verifica a capacidade do banco de VRAM e o orçamento de cada pose isolada no modo escolhido.

O manifesto aponta para as imagens por caminho relativo e situa a âncora em coordenadas locais do PNG. `priority` é opcional e o padrão é `true`.

```json
{
  "frames": [
    {"image": "actor.png", "anchor": [17, 48], "palette": 2},
    {"image": "actor.png", "anchor": [0, 0], "palette": 3, "priority": false}
  ]
}
```

```powershell
py -3.14 tools/pack_indexed_metasprites.py build/sprite-format-audit-20261203/synthetic/frames.json build/sprite-format-audit-20261203/example --tile-base 1280 --tile-limit 1320 --mode h40
```

Os números acima são de um teste sintético. Selecione os valores pelo layout da cena de destino. `tiles.bin` é o banco a transferir para o tile base. `poses.bin` está no formato de sub-tabela lido por `draw_pose_table` da cidade. A cena precisa associar cada pose a uma duração e somar a ocupação simultânea do personagem, inimigos, itens e efeitos. STG1A mantém seus próprios descritores de frames e sequências.

Uma decodificação independente recompôs pixel por pixel as duas poses da amostra sintética de 35×49, incluindo o preenchimento para 40×56. O banco reaproveitou os mesmos 32 tiles para as duas poses. O teste também verificou a rejeição de um intervalo insuficiente de VRAM e de uma pose com largura de linha excessiva em H32, aceita em H40. A validação foi feita em software.
