# T271f · Repetir a validação

Os comandos partem da raiz do projeto em PowerShell. As capturas e os testes têm destinos exclusivos. Use uma cópia de trabalho com destinos de saída novos para repetir o processo. Os arquivos já presentes são as evidências desta execução. Nenhum teste de partida dupla carrega estado ou grava a RAM do Mega CD. As sondagens de cartucho e os ensaios de calibração são separados.

## Referências locais

Use as mídias, BIOS e núcleo locais já indicados em `probe.py` e `twice.py`, as imagens Docker `valis-t223` e `valis-t223pal`, Python, NumPy e Pillow. Mantenha a pasta de base, as referências de T263 a T270 e as capturas de T270h. As campanhas partem do boot e da seleção pelo controle. A contagem de quadros é a do Genesis Plus GX.

A referência T270h em `build/t271` foi gerada com `run.ps1 t270h`, `retry.ps1 t270h`, `ring.ps1 t270h`, `rises.ps1 t270h` e `reentry.ps1 t270h`. Os pares contínuos da referência usam os mesmos três comandos de captura abaixo, substituindo a revisão por `t270h`. Para os pares numéricos, use `turn`. Os ensaios antigos com `scout` nesses dois pares não terminaram a segunda morte. Os pares mistos usam `contact`. Os nomes descrevem as táticas de entrada, inclusive quando outro ataque termina a luta.

## Discos e controles

Na cópia para reprodução, reserve nomes de revisão e pastas ainda não usados. O exemplo mostra os argumentos efetivos em uma árvore sem as saídas T271f. A primeira execução de `probe.py` foi feita antes das builds finais, em destinos MD limpos. Os 570 registros de cada modo e as amostras foram confrontados com a rodada do T270.

```powershell
$env:PYTHONUTF8='1'
$env:VALIS_REV='t271f'
$env:OPENBLAS_NUM_THREADS='1'
python -B build/t271/probe.py 28 NTSC
python -B build/t271/probe.py 28 PAL
pwsh -NoProfile -File build/t271/build.ps1 NTSC t271f
pwsh -NoProfile -File build/t271/build.ps1 PAL t271f
pwsh -NoProfile -File build/t271/validate.ps1 t271f
pwsh -NoProfile -File build/t271/retry.ps1 t271f
pwsh -NoProfile -File build/t271/ring.ps1 t271f
pwsh -NoProfile -File build/t271/rises.ps1 t271f
pwsh -NoProfile -File build/t271/reentry.ps1 t271f
pwsh -NoProfile -File build/t271/twice.ps1 t271f scout NTSC,PAL ring-ring,red-red,ice-ice,life-life 3
pwsh -NoProfile -File build/t271/turn.ps1 t271f turn NTSC,PAL 10787-10787,10789-10789 3
pwsh -NoProfile -File build/t271/contact.ps1 t271f contact NTSC,PAL ice-red,10789-10787,life-10789 3
```

Cada rota contínua guarda os botões e os campos da sala em `trace.csv`. O arquivo `video.gxz` guarda por quadro os primeiros 0x22550 bytes do estado serializado, seguidos do RGB565 nativo. O primeiro bloco é absoluto e os seguintes usam XOR com o anterior e zlib sem perdas. A captura começa em 9615 no NTSC e 9597 no PAL, depois do boot. O controle prossegue até 390 quadros após a segunda recarga, inclusive.

## Verificação final

Use os scripts de `build/t271/final` diretamente. A cópia de preparação e os comparadores de `build/t271` são históricos. O script `batch.py` reaproveita apenas rotas já verificadas em `checked`. Para reavaliar uma rota de forma independente sem tocar nas evidências, escolha um novo sufixo de saída como no último comando.

```powershell
python -B build/t271/final/batch.py
python -B build/t271/final/proof.py
python -B build/t271/final/ledger.py
python -B build/t271/final/boards.py
python -B build/t271/final/regression.py confirmed *> build/t271/final/confirmed.log
python -B build/t271/final/seal.py *> build/t271/final/seal-2.log
python -B build/t271/final/report.py
python -B build/t271/final/repeat.py PAL ring-ring scout t271f revisao_independente
```

O script de regressão cria uma subpasta nova. Para repetir só a suíte com as capturas preservadas, use um nome inédito como `conferencia2` no lugar de `confirmed` e outro nome para o log. As 18 etapas finais estão em `confirmed/results.txt`. Os primeiros logs de mapas e a pasta `recheck` registram o diagnóstico das diferenças de escrita com o vídeo desativado. O primeiro log de conferência dos arquivos de entrada precede a identificação de que a build inicial usava o cabeçalho cemetery.h da imagem Docker. O arquivo adicional explícito da build final foi comparado à cópia local anterior em `base`.

Os campos de data ISO variam com a hora da compilação. Nesta rodada, a diferença ficou nos bytes de hora, minuto e segundo. A verificação lê os valores no descritor da própria ISO e confronta a RAM. Para uma repetição em outra data, confira também os bytes de ano, mês e dia. Os hashes dos arquivos internos ficam em `disc.csv`.

O relatório abre localmente em `build/t271/index.html`. Os CUEs devem continuar junto aos arquivos e caminhos relativos da mídia. O disco de distribuição permaneceu intocado.
