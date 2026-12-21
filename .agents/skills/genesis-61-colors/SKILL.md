---
name: genesis-61-colors
description: Adapt user-supplied pixel art, sprite sheets, HUD and backgrounds for Sega Genesis, Mega Drive or Mega CD using a 61-color scene budget. Export and audit 4bpp tiles and CRAM.
---

# Genesis pixel art

1. Inventory the HUD, scenery, characters, attacks, damage flashes and boss that coexist in the busiest frame. Work on copies. Prefer native transparent layers over video stills. Record the source and coordinates of each frame.
2. Use four lines of 16 CRAM entries. Reserve index zero on every line for transparency. Use entry 0 of line zero for the backdrop. The project budget is 4 × 15 opaque colors plus one backdrop, without raster palette changes or shadow/highlight.
3. Compose up to four PNG sheets, one per line. Put every pose sharing a palette on the same sheet. Keep integer coordinates, registration points and binary alpha. Pad on the right and bottom to multiples of eight. Assign one palette per hardware sprite or background tile.
4. Run `python scripts/genesis61.py hud.png city.png effects.png actors.png --out build/scene --backdrop 000000` from the skill directory with NumPy and Pillow. Choose a fresh output directory. Each sheet produces a preview and a row-major tile stream with high nibble first. Use scene.json for the line assignments. Load cram.bin as 64 big-endian 0000BBB0GGG0RRR0 words with zero high bits. Reorder tiles by column within each hardware sprite before sprite DMA. Preserve the existing tile map, priority and flip bits.
5. Check silhouettes at 1× against bright and dark backgrounds. If quantization merges a face, outline or weapon highlight, group colors manually and repack the whole sheet. Never interpolate frames.
6. Audit rendered PAL and NTSC frames, including HUD, spells, damage and transitions. Record peak visible colors and frame numbers. Verify tile indices, palette assignments, VRAM capacity and scanline sprite limits separately. The exported budget alone cannot prove those limits.
