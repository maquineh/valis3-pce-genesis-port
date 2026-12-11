# Itens e power-ups do Mega Drive e PC Engine

Os manuais japoneses descrevem as mesmas famílias de coletáveis. A correspondência usa o efeito de cada item. As posições e a frequência de aparecimento dependem da versão. [Mega Drive, itens e HUD, pp. 12–13](https://cdn-ak.f.st-hatena.com/images/fotolife/j/jackallsasaki/20240323/20240323224226.jpg) · [PC Engine, itens, folha 7 do PDF](https://cdn.rwemulator.com/manuals/pcecd/Valis%20III%20%28ja%29.pdf#page=7)

| Função | Mega Drive / Genesis | PC Engine CD |
| --- | --- | --- |
| Recuperar 4 HP | Heal, coração pequeno | Heal, coração pequeno |
| Recuperar 16 HP | Recover, coração grande | Recover, coração grande |
| Recuperar 2 MP | Cristal pequeno. O manual japonês do MD imprime **B Magic** nessa descrição | **S Magic**, cristal pequeno |
| Recuperar 8 MP | Cristal grande. O manual japonês do MD imprime **S Magic** nessa descrição | **B Magic**, cristal grande |
| Subir a capacidade da barra de ataque | Power Up, espada. A barra pode chegar ao terceiro nível | Power Up, espada. Um nível por coleta até o terceiro |
| Acelerar a recarga da barra de ataque | Energy Speed, espadas cruzadas | Energy Speed, espadas cruzadas |
| Ganhar uma vida | 1UP | 1UP |
| Habilitar uma magia | Fire, Blizzard e Thunder | Fogo, gelo e trovão |
| Liberar um coletável | Caixa de item quebrável | Caixa de item quebrável. O manual também descreve itens no mapa e itens que aparecem ao derrotar inimigos |

A edição japonesa do Mega Drive imprime **B = 2 MP** e **S = 8 MP**. O manual japonês do PCE traz a atribuição inversa. Um relato de jogo do Genesis confirma **2 MP para o cristal pequeno** e **8 MP para o grande**. O pareamento usa a quantidade recuperada. Os IDs internos do cartucho e o vínculo entre a coleta em execução e a etiqueta impressa seguem em aberto. [Manual japonês do Mega Drive, p. 13](https://cdn-ak.f.st-hatena.com/images/fotolife/j/jackallsasaki/20240323/20240323224226.jpg) · [Manual japonês do PC Engine, folha 7](https://cdn.rwemulator.com/manuals/pcecd/Valis%20III%20%28ja%29.pdf#page=7) · [Observações de jogo no Genesis](https://gamefaqs.gamespot.com/genesis/586576-valis-iii/faqs/43860) · [Observações de jogo no PCE](https://www.shumi-gatari-blog.com/%E3%83%B4%E3%82%A1%E3%83%AA%E3%82%B9%EF%BC%93%EF%BC%88pc%E3%82%A8%E3%83%B3%E3%82%B8%E3%83%B3%E7%89%88%EF%BC%89%E3%81%AE%E7%B4%B9%E4%BB%8B%E3%81%A8%E6%94%BB%E7%95%A5%EF%BC%88%E5%9F%BA%E6%9C%AC%E3%82%A2/1252/)

Os itens elementais equipam o tipo da magia. Os cristais repõem o recurso gasto para lançá-la. O ataque também varia pelo personagem escolhido. A equivalência do item elemental fica no efeito que habilita, com custo e execução definidos na lógica de cada versão. [Mega Drive, ataques especiais, pp. 14–15](https://cdn-ak.f.st-hatena.com/images/fotolife/j/jackallsasaki/20240323/20240323224231.jpg) · [PC Engine, ataques especiais, folha 8](https://cdn.rwemulator.com/manuals/pcecd/Valis%20III%20%28ja%29.pdf#page=8)

Na cidade do Sega CD, os itens aplicam os dois valores de cura e os dois de recuperação de MP. Nível da arma e recarga têm estados independentes. O jogador equipa um elemento por vez e começa com três vidas, com limite de seis. Ao perder uma vida, o nível da arma, a recarga, o elemento e o MP voltam ao estado inicial. Os locais de coleta e os ícones foram feitos para os telhados desta versão. [Implementação da cidade](../game/src/city_items.h)

## Teste combinado no Sega CD

Gerei um [disco de diagnóstico independente](../build/megacd-sprite-mix-20261203/spritecheck.cue) com dois inimigos de 39×39, três itens de 16×16 e duas instâncias de um efeito de 25×15 animado em duas poses. A arte usa formas geométricas sintéticas. Uma instância do inimigo é espelhada. Um efeito se sobrepõe ao outro inimigo e uma segunda instância do efeito aparece além de X=256, dentro da largura do H40.

O empacotador gerou **53 tiles** (1.696 bytes) e **96 bytes de poses**. O Sub CPU copiou o banco do programa de boot para a Word RAM em modo 2M e entregou a memória ao Main CPU. O Main CPU enviou os tiles ao VDP e escreveu a SAT a partir dos offsets e atributos das poses.

| Verificação | Resultado |
| --- | --- |
| Boot do CUE/ISO com BIOS US, Genesis Plus GX 1.7.6 | H40 NTSC, 320×224, 59,923 Hz |
| Word RAM e VRAM | Banco e descritores idênticos na Word RAM. Os 1.696 bytes de tiles coincidiram na VRAM a partir de `$A000` |
| Quadro misto | 13 entradas SAT, pico de 9 por linha, soma máxima de 192 pixels de sprite por linha. As quatro linhas de CRAM foram usadas |
| Poses do efeito | Os quadros 1300 e 1325 coincidiram com todos os 71.680 pixels de cada referência calculada a partir dos PNGs, incluindo transparência, espelhamento e sobreposição |

[Quadro 1300](../build/megacd-sprite-mix-20261203/verified/frame_1300.png) · [Quadro 1325](../build/megacd-sprite-mix-20261203/verified/frame_1325.png) · [Medições do emulador](../build/megacd-sprite-mix-20261203/verified/runtime-check.json) · [Verificador](../build/megacd-sprite-mix-20261203/verify_runtime.py)

O ensaio validou a composição visual e a transferência do banco em um disco sintético executado sob emulação. A lógica de coleta, o cenário com paletas concorrentes, o perfil PAL e o console físico ficaram fora da cobertura do ensaio. O código e os recursos da demonstração estão no diretório do disco de diagnóstico.

## Coleta na cidade do Sega CD

No teste de integração, o emulador entrou na cidade pelo menu e percorreu o caminho até os telhados. O roteiro preparou posições e valores iniciais em RAM para exercitar casos específicos. A remoção dos itens, os efeitos e as alterações de vida, MP, carga e vidas extras foram produzidas pelo código normal do jogo. No quadro 5605, Heal elevou a vida de 10 para 14 HP. Entre as nove entradas da SAT estavam o inimigo, a onda da espada e o brilho da coleta. O ícone de Heal saiu da tabela no mesmo quadro.

O roteiro também conferiu a reposição de 16 HP, os cristais de 2 e 8 MP, os limites de vida e MP, o 1UP até seis vidas, as caixas que liberam upgrades e a reposição de 2 MP se uma caixa de potência é aberta no nível máximo. A recarga completa no nível 3 levou 67 atualizações e caiu para 45 com Energy Speed. Os lançamentos elementais consumiram 4 MP para fogo, 3 para gelo e 6 para trovão. Os efeitos foram adaptados ao combate que já existia nesta cidade. [Medições no emulador](../build/city-pickups-20261203/pickup-replay/pickups.json) · [Roteiro reproduzível](../tools/test_city_pickups.py) · [Referência dos custos e da recarga no PCE](https://www.shumi-gatari-blog.com/%E3%83%B4%E3%82%A1%E3%83%AA%E3%82%B9%EF%BC%93%EF%BC%88pc%E3%82%A8%E3%83%B3%E3%82%B8%E3%83%B3%E7%89%88%EF%BC%89%E3%81%AE%E7%B4%B9%E4%BB%8B%E3%81%A8%E6%94%BB%E7%95%A5%EF%BC%88%E5%9F%BA%E6%9C%AC%E3%82%A2/1252/)

Os 416 bytes dos ícones foram conferidos na VRAM. A cidade usa o endereço antigo dos itens, `$A000`, para a janela do HUD. O banco novo fica entre os tiles 672 e 684, antes do início das legendas do chefe no tile 700. [Disco de teste](../build/city-pickups-20261203/city-pickups-ready.cue) · [Captura da coleta](../build/city-pickups-20261203/pickup-replay/pickup-combat.png)

A regressão com controles normais avançou pela introdução e pelos telhados, venceu o chefe e chegou a STG2A. O teste rodou no Genesis Plus GX 1.7.6 com BIOS US. [Resultado da travessia](../build/city-pickups-20261203/city-full-replay.log)

## Itens nas demais fases do Sega CD

O mesmo inventário atende a cidade e os 11 outros módulos jogáveis no disco. Os itens aparecem em STG1A, STG2A, STG2A2, STG2B, STG2C, sala verde, corredor e chefe de STG2C, STG3A, STG4A e área alternativa de STG4A. As posições e os efeitos foram ajustados às salas e ao combate já disponíveis no port. STG3B, STG4B, STG4C e STG5A ainda aguardam módulos de jogo. [Estado das fases](stage-status.md)

O núcleo residente mantém HP, MP, potência, recarga rápida, magia equipada, vidas e itens já coletados entre cargas de módulo. Ao perder uma vida, potência, recarga, MP e magia voltam aos valores iniciais. O checkpoint v3 também guarda esse inventário na BRAM.

| Teste de transição no Genesis Plus GX com BIOS US | Inventário confirmado na chegada |
| --- | --- |
| Cidade → STG2A após o chefe | 8 HP, 20 MP, potência 2, recarga normal, trovão, 5 vidas |
| STG2A → STG2A2 → STG2B → STG2C → chefe → STG3A → STG2A | 24 HP, 8 MP, potência 3, recarga rápida, trovão, 5 vidas |

O teste dirigido preparou posições do jogador e condições de combate para cobrir caixas abertas por ataque, coleta por sobreposição, cura de 10 para 14 HP, ganho de MP, troca de magia e custo de lançamento. Ele comparou o inventário na saída e na entrada em cada troca de módulo e verificou que um item coletado continuava ausente ao retornar a STG2A. Um segundo teste atravessou a rota com controles normais, derrotou o chefe e conferiu o CRC do checkpoint. [Inventário por quadro](../build/campaign-pickups-20261203/chain-verified/campaign.json) · [Roteiro de coleta](../tools/test_campaign_pickups.py) · [Disco de teste](../build/campaign-pickups-20261203/campaign-verified.cue)

Os módulos acessíveis pelo menu também passaram no teste de coleta. A sala verde rendeu 2 MP, a caixa do corredor ativou a recarga rápida e STG1A rendeu 8 MP. Em STG4A, o teste coletou o cristal grande e trovão, lançou a magia e terminou com 2 MP. A área alternativa de STG4A confirmou que o Heal some ao ser recolhido com o HP cheio. [Resultado da transição da cidade](../build/campaign-pickups-20261203/verified-city/handoff.json) · [Trovão em STG4A](../build/campaign-pickups-20261203/verified-10/campaign.json)

## Inventário salvo na BRAM

O jogo grava a fase, a posição e o inventário no mesmo bloco de 64 bytes ao passar de fase ou ao apertar START durante a fase para voltar ao título. CONTINUE restaura o último checkpoint válido. Um jogo novo começa com três vidas, 24 HP, 0 MP, potência 1 e os coletáveis disponíveis. Saves v1 e v2 carregam a fase e a posição quando registrada e começam com o inventário padrão. O próximo checkpoint grava no formato novo. [Formato do checkpoint](../game/src/scene_save_format.h)

No Genesis Plus GX com BIOS US, a rota dirigida coletou 13 itens em seis módulos. Depois de salvar em STG2A, o teste fechou o emulador e iniciou outro processo com a mesma BRAM. CONTINUE restaurou a posição `(76, 160)`, 24 HP, 8 MP, potência 3, recarga rápida, trovão, cinco vidas e todos os registros de coleta. O personagem voltou a passar pelo local do primeiro coletável com a caixa ainda ausente. Um segundo boot com um byte do inventário mais recente alterado retomou o checkpoint válido anterior, que vinha da transição e tinha posição `(32, 160)`. A suíte do título também abriu um save v2 criado pelo disco anterior e gravou um v3 no outro slot. [Resultados do reinício](../build/campaign-save-20261203/verified-reboot/reboot.json) · [Disco de teste](../build/campaign-save-20261203/campaign-reboot.cue)

### Reinício em Mega CD europeu

O disco EU/PAL foi compilado a partir do código atual e executado no Genesis Plus GX com a BIOS europeia Model 1 fornecida no workspace. Os três boots rodaram a 49,701 fps e o teste usou `scd_E.brm`. Antes de escolher CONTINUE no processo novo, a RAM tinha o inventário inicial. Após a escolha, o jogo restaurou STG2A em `(76, 160)`, 24 HP, 8 MP, potência 3, recarga rápida, trovão, cinco vidas e os 13 itens recolhidos em seis módulos. O roteiro atravessou de novo o ponto da primeira caixa e verificou que ela não liberou outro item. Ao alterar um byte no inventário mais recente, o teste voltou ao checkpoint automático anterior, em `(32, 160)`, com os mesmos itens e atributos. [Resultados do reinício PAL](../build/campaign-save-pal-20261203/verified-reboot/reboot.json) · [Disco EU/PAL](../build/campaign-save-pal-20261203/campaign-save-eu-pal.cue)
