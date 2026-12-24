PROJECT_ID := valis3
TARGET := MEGACD
PROJECT_NAME := "VALIS III SEGA CD"
REGION := US
VIDEO := NTSC
SRC_PATH := src
RES_PATH := res
BUILD_PATH := build
DISC_PATH := disc
MEGADEV_PATH ?= /opt/megadev
SGDK ?= /opt/sgdk
CC_FLAGS := -O2 -fomit-frame-pointer -ffunction-sections -fdata-sections -DSGDK_SCENES
include $(MEGADEV_PATH)/megadev.make
include scenes.mk

.PHONY: all
all: valis3.iso
valis3.iso: disc/ipx.mmd disc/spx.smd $(SCENE_MODULES)
disc/ipx.mmd: ipx_layout.s main/ipx_init.s ipx.c
disc/spx.smd: spx_layout.s std_init.s spx.c build/sp.bin

# Build SGDK sources with the same 68000 ABI as the Sega CD loader. Only
# functions reachable from the scene renderer are linked into Word RAM.
SGDK_CFLAGS := -m68000 -O2 -ffunction-sections -fdata-sections -fno-builtin -I$(SGDK)/inc -I$(SGDK)/res
build/sdk_%.o: $(SGDK)/src/%.c
	$(CC) $(SGDK_CFLAGS) -c $< -o $@
build/scene.o: src/sgdk_scene.c src/sgdk_terrain.h
	$(CC) $(SGDK_CFLAGS) -c $< -o $@
build/stage1a.o: src/sgdk_scene.c src/sgdk_terrain.h src/stage1a_play.h src/stage1a_player.h src/stage1a_events.h src/stage1a_event_data.h
	$(CC) $(SGDK_CFLAGS) -DSTAGE1A_PLAY -c $< -o $@
build/scene_%.o: src/scene_%.s
	$(AS) -m68000 $< -o $@
SCENE_OBJECTS := build/shared_mmd_layout.s.o build/std_init.s.o build/sgdk_cd.c.o build/sdk_dma.o build/sdk_vdp.o

disc/s001.mmd: PLAY_OBJECT = build/stage1a.o
$(filter-out disc/s001.mmd,$(SCENE_MODULES)): PLAY_OBJECT = build/scene.o
disc/s001.mmd: build/stage1a.o
$(filter-out disc/s001.mmd,$(SCENE_MODULES)): build/scene.o
$(SCENE_MODULES): disc/s%.mmd: build/scene_%.o $(SCENE_OBJECTS) disc/ipx.mmd
	$(LD) -T $(CFG_PATH)/module_mmd.ld --gc-sections -u init -u main --defsym next_module=0x$(shell $(NM) build/ipx.mmd.elf | awk '$$3=="next_module"{print $$1}') \
	    $(SCENE_OBJECTS) $(PLAY_OBJECT) build/scene_$*.o -o build/s$*.elf
	$(OBJCPY) -O binary build/s$*.elf $@
