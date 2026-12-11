#!/bin/sh
set -eu
work=$(mktemp -d)
cd "$work"
mkdir src build disc res
cp /repo/game/src/* src/
for file in engine.h shared.h spx.c; do
    cp "/repo/game/src/sgdk_$file" "src/$file"
done
cp /repo/game/sgdk.mk makefile
python3 /repo/tools/sgdk_scene_modules.py /repo/build/sgdk_scenes /repo/build/extracted/retail_audio/manifest.json .
make all
python3 /repo/tools/verify_sgdk_iso.py valis3.iso disc
cp valis3.iso /out/
cp build/s001.elf /out/stage1a.elf
