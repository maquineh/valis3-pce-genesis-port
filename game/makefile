################################################################################
# VALIS III - PC Engine CD -> Sega Mega CD port
# Builds with megadev (Sega Mega CD devkit) inside the megacd-build toolchain.
################################################################################

## Project ID (max 11 chars, ASCII only)
PROJECT_ID:=valis3

## Build target: MEGACD (bootable Mega CD disc image)
TARGET:=MEGACD

PROJECT_NAME:="VALIS III MEGA CD"
HEADER_SOFTWARE_ID="VALIS III MDCD"
HEADER_DISC_ID:="SEGADISCSYSTEM"

## Region: US security code (NTSC, 60Hz - matches the NTSC-J source)
REGION?=US
VIDEO?=NTSC

## Paths (relative to this makefile)
SRC_PATH:=src
RES_PATH:=res
BUILD_PATH:=build
DISC_PATH:=disc

## Optimisation flags for the 68000
CC_FLAGS?=-O2 -fomit-frame-pointer -ffunction-sections -fdata-sections
ifeq ($(VIDEO),PAL)
CC_FLAGS+=-DVALIS3_PAL
endif
AS_FLAGS?=
LD_FLAGS?=

## megadev location (inside the toolchain container)
MEGADEV_PATH?=/opt/megadev

include $(MEGADEV_PATH)/megadev.make

all: \
	$(DISC_PATH)/ipx.mmd \
	$(DISC_PATH)/spx.smd \
	$(DISC_PATH)/game.mmd \
	$(DISC_PATH)/stage1.mmd \
	$(DISC_PATH)/stage2.mmd \
	$(DISC_PATH)/stage2b.mmd \
	$(DISC_PATH)/lake.mmd \
	$(DISC_PATH)/stage3a.mmd \
	$(DISC_PATH)/castle2.mmd \
	$(DISC_PATH)/castle3.mmd \
	$(DISC_PATH)/stage3b.mmd \
	$(DISC_PATH)/stage2c.mmd \
	$(DISC_PATH)/stage2cg.mmd \
	$(DISC_PATH)/stage2cb.mmd \
	$(DISC_PATH)/stage1a.mmd \
	$(DISC_PATH)/stage4ax.mmd \
	$(DISC_PATH)/stage4a.mmd \
	$(DISC_PATH)/stage4a2.mmd \
	$(DISC_PATH)/stage4b.mmd \
	$(DISC_PATH)/stage4b2.mmd \
	$(DISC_PATH)/stage4b3.mmd \
	$(DISC_PATH)/stage4c.mmd \
	$(DISC_PATH)/stage4c2.mmd \
	$(DISC_PATH)/stage4c3.mmd \
	$(DISC_PATH)/gallery.mmd \
	$(DISC_PATH)/tower.mmd \
	$(DISC_PATH)/stage2a2.mmd \
	$(DISC_PATH)/stg2boss.mmd \
	$(PROJECT_ID).iso

## Keep the meeting and descent on their original CD load frames after
## dropping the obsolete event atlas. Pad the file, outside the linked
## Word RAM image. GNU truncate '>' only extends shorter files.
.PHONY: stage1a-disc-padding
stage1a-disc-padding: $(DISC_PATH)/stage1a.mmd
	truncate -s '>$(if $(filter PAL,$(VIDEO)),262216,261524)' $<

## ISO generation must wait for every module, including on parallel builds.
$(PROJECT_ID).iso: | stage1a-disc-padding
$(PROJECT_ID).iso: \
	$(BUILD_PATH)/boot.bin \
	$(DISC_PATH)/ipx.mmd \
	$(DISC_PATH)/spx.smd \
	$(DISC_PATH)/game.mmd \
	$(DISC_PATH)/stage1.mmd \
	$(DISC_PATH)/stage2.mmd \
	$(DISC_PATH)/stage2b.mmd \
	$(DISC_PATH)/lake.mmd \
	$(DISC_PATH)/stage3a.mmd \
	$(DISC_PATH)/castle2.mmd \
	$(DISC_PATH)/castle3.mmd \
	$(DISC_PATH)/stage3b.mmd \
	$(DISC_PATH)/stage2c.mmd \
	$(DISC_PATH)/stage2cg.mmd \
	$(DISC_PATH)/stage2cb.mmd \
	$(DISC_PATH)/stage1a.mmd \
	$(DISC_PATH)/stage4ax.mmd \
	$(DISC_PATH)/stage4a.mmd \
	$(DISC_PATH)/stage4a2.mmd \
	$(DISC_PATH)/stage4b.mmd \
	$(DISC_PATH)/stage4b2.mmd \
	$(DISC_PATH)/stage4b3.mmd \
	$(DISC_PATH)/stage4c.mmd \
	$(DISC_PATH)/stage4c2.mmd \
	$(DISC_PATH)/stage4c3.mmd \
	$(DISC_PATH)/gallery.mmd \
	$(DISC_PATH)/tower.mmd \
	$(DISC_PATH)/stage2a2.mmd \
	$(DISC_PATH)/stg2boss.mmd

clean:
	@rm -f $(PROJECT_ID).iso $(DISC_PATH)/*.mmd $(DISC_PATH)/*.smd $(BUILD_PATH)/* > /dev/null 2>&1

## The IPX: the kernel that runs after the boot sector. It loads the first
## user module (the title screen) and provides the engine services.
## (note: headers must not be listed as prerequisites - megadev's pattern rule
##  turns every prerequisite into a .o target, so we do clean builds instead)
$(DISC_PATH)/ipx.mmd: \
	ipx_layout.s \
	main/ipx_init.s \
	campaign_items_ram.s \
	city_items_res.s \
	ipx.c

# The SDK resumes the next ISO directory sector at count * 32, while
# find_file and the writer both advance 22 bytes. Patch a build-local copy.
$(BUILD_PATH)/cdrom_cache.inc: $(MEGADEV_PATH)/lib/sub/cdrom.s
	sed 's/mulu.w  #0x20, d0/mulu.w  #22, d0/' $< > $@
	grep -q 'mulu.w  #22, d0' $@

$(BUILD_PATH)/sp.s.o: | $(BUILD_PATH)/cdrom_cache.inc

# Megadev passes $^ to GCC. Track these inputs without compiling them.
$(BUILD_PATH)/city.c.o: .EXTRA_PREREQS := $(addprefix $(SRC_PATH)/,city_late.h stage1_boss.h)
$(BUILD_PATH)/stage1a_state.c.o: .EXTRA_PREREQS := $(addprefix $(SRC_PATH)/,stage1a_room2_late_event_assets.h stage1a_roof.h stage1a_magic.h stage1_boss.h)
$(BUILD_PATH)/stage1a_state_res.s.o: .EXTRA_PREREQS := $(addprefix $(RES_PATH)/gfx/,stage1a_room2_late_event_tiles.bin city_boss.bin)

## The sub-CPU kernel loaded by sp.s during boot.
$(DISC_PATH)/spx.smd: \
	spx_layout.s \
	std_init.s \
	cham_voice_res.s \
	city_sfx_res.s \
	spx.c \
	$(BUILD_PATH)/sp.bin

## The game module: the title screen / stage logic
$(DISC_PATH)/game.mmd: \
	shared_mmd_layout.s \
	std_init.s \
	game.c \
	game_res.s \
	$(DISC_PATH)/ipx.mmd

## First playable stage: the Genesis city, from the street to the rooftops
$(DISC_PATH)/stage1.mmd: \
	shared_mmd_layout.s \
	stage1a_init.s \
	city.c \
	city_res.s \
	$(DISC_PATH)/ipx.mmd

## Stage 2: real save-state BAT/VRAM/CRAM snapshot
$(DISC_PATH)/stage2.mmd: \
	shared_mmd_layout.s \
	$(if $(filter PAL,$(VIDEO)),stage1a_init.s,std_init.s) \
	stage2_state.c \
	stage2_state_res.s \
	$(DISC_PATH)/ipx.mmd

## Stage 2B: real .mc2 save-state forest room
$(DISC_PATH)/lake.mmd: shared_mmd_layout.s std_init.s stage2b_state.c lake_res.s $(DISC_PATH)/ipx.mmd

$(DISC_PATH)/stage2b.mmd: \
	shared_mmd_layout.s \
	stage1a_init.s \
	stage2b_state.c \
	stage2b_state_res.s \
	$(DISC_PATH)/ipx.mmd

## Stage 3A: real .mc4 save-state ice castle
$(DISC_PATH)/stage3a.mmd: shared_mmd_layout.s std_init.s castle.c castle0.s $(DISC_PATH)/ipx.mmd

$(DISC_PATH)/castle2.mmd: shared_mmd_layout.s std_init.s castle.c castle1.s $(DISC_PATH)/ipx.mmd

$(DISC_PATH)/castle3.mmd: shared_mmd_layout.s std_init.s castle.c castle2.s $(DISC_PATH)/ipx.mmd

$(DISC_PATH)/stage3b.mmd: \
	shared_mmd_layout.s \
	std_init.s \
	road.c \
	road_res.s \
	$(DISC_PATH)/ipx.mmd

## Stage 2C: real .mc2 save-state blue brick dungeon
$(DISC_PATH)/stage2c.mmd: \
	shared_mmd_layout.s \
	std_init.s \
	keep.c \
	keep0.s \
	$(DISC_PATH)/ipx.mmd

## Stage 2C green room: one wrapped 32x24 window from the .mc3 capture
$(DISC_PATH)/stage2cg.mmd: \
	shared_mmd_layout.s \
	std_init.s \
	keep.c \
	keep1.s \
	$(DISC_PATH)/ipx.mmd

## Stage 2C castle corridor: one window from the root .mc3 capture
$(DISC_PATH)/stage2cb.mmd: \
	shared_mmd_layout.s \
	std_init.s \
	keep.c \
	keep2.s \
	$(DISC_PATH)/ipx.mmd

$(DISC_PATH)/gallery.mmd: shared_mmd_layout.s std_init.s gallery.c gallery_res.s $(DISC_PATH)/ipx.mmd

$(DISC_PATH)/tower.mmd: shared_mmd_layout.s std_init.s tower.c tower_res.s $(DISC_PATH)/ipx.mmd

## Stage 2A room 2: real .mc1 save-state seaside cliffs
$(DISC_PATH)/stage2a2.mmd: \
	shared_mmd_layout.s \
	stage1a_init.s \
	stage2a2_state.c \
	stage2a2_state_res.s \
	$(DISC_PATH)/ipx.mmd

## Full phase 4 rooms share the resident combat loop.
$(DISC_PATH)/stage4a.mmd: shared_mmd_layout.s std_init.s stage4a_capture.c stage4a_capture_res.s phase4a0.s $(DISC_PATH)/ipx.mmd
$(DISC_PATH)/stage4a2.mmd: shared_mmd_layout.s std_init.s stage4a_capture.c stage4a_capture_res.s phase4a1.s $(DISC_PATH)/ipx.mmd
$(DISC_PATH)/stage4b.mmd: shared_mmd_layout.s std_init.s stage4a_capture.c stage4a_capture_res.s phase4b0.s $(DISC_PATH)/ipx.mmd
$(DISC_PATH)/stage4b2.mmd: shared_mmd_layout.s std_init.s stage4a_capture.c stage4a_capture_res.s phase4b1.s $(DISC_PATH)/ipx.mmd
$(DISC_PATH)/stage4b3.mmd: shared_mmd_layout.s std_init.s stage4b3_capture.c stage4a_capture_res.s phase4b2.s $(DISC_PATH)/ipx.mmd
$(DISC_PATH)/stage4c.mmd: shared_mmd_layout.s std_init.s stage4a_capture.c stage4a_capture_res.s phase4c0.s $(DISC_PATH)/ipx.mmd
$(DISC_PATH)/stage4c2.mmd: shared_mmd_layout.s std_init.s stage4a_capture.c stage4a_capture_res.s phase4c1.s $(DISC_PATH)/ipx.mmd
$(DISC_PATH)/stage4c3.mmd: shared_mmd_layout.s std_init.s stage4a_capture.c stage4a_capture_res.s phase4c2.s $(DISC_PATH)/ipx.mmd

$(DISC_PATH)/stage1a.mmd: \
	shared_mmd_layout.s \
	stage1a_init.s \
	stage1a_state.c \
	stage1a_state_res.s \
	$(DISC_PATH)/ipx.mmd

$(DISC_PATH)/stage4ax.mmd: \
	shared_mmd_layout.s \
	std_init.s \
	stage4a_state.c \
	stage4a_state_res.s \
	$(DISC_PATH)/ipx.mmd

## STG2C dungeon boss; the corridor and captured player resources are shared.
$(DISC_PATH)/stg2boss.mmd: \
	shared_mmd_layout.s \
	std_init.s \
	stage2boss_state.c \
	stage2boss_res.s \
	stage2c_b_state_res.s \
	stage2_state_res.s \
	$(DISC_PATH)/ipx.mmd

# Each movie shares one RAM-resident player. The first 8 KiB contain its MMD
# header and code. Larger chapters cache their remaining records on the Sub CPU.
STORY_NUMBERS := 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20 21
STORY_MODULES := $(foreach n,$(STORY_NUMBERS),$(DISC_PATH)/story$(n).mmd)
STORY_EXT := $(patsubst $(RES_PATH)/gfx/%,$(DISC_PATH)/%,$(wildcard $(RES_PATH)/gfx/story*.ext))

.PHONY: story
story: $(STORY_MODULES) $(STORY_EXT)
$(PROJECT_ID).iso: $(STORY_MODULES) $(STORY_EXT) $(DISC_PATH)/party.bin

$(DISC_PATH)/party.bin: $(RES_PATH)/gfx/party.bin $(RES_PATH)/audio/boss1.pcm
	@test "$$(wc -c < $<)" -eq 47104
	@test "$$(wc -c < $(word 2,$^))" -eq 8192
	@cat $^ > $@

$(BUILD_PATH)/player.mmd: story_layout.s std_init.s story.c $(DISC_PATH)/ipx.mmd

$(BUILD_PATH)/midplayer.mmd: story_layout.s std_init.s story_mid.c $(DISC_PATH)/ipx.mmd

MID_MOVIES := $(foreach n,13 14 15 16 17,$(DISC_PATH)/story$(n).mmd)
$(MID_MOVIES): $(BUILD_PATH)/midplayer.mmd
$(filter-out $(MID_MOVIES),$(STORY_MODULES)): $(BUILD_PATH)/player.mmd

$(STORY_MODULES): $(DISC_PATH)/story%.mmd: $(RES_PATH)/gfx/story%.bin
	@test "$$(wc -c < $(filter %.mmd,$^))" -le 8192
	@dd if=$(filter %.mmd,$^) of=$@ bs=8192 conv=sync status=none
	@cat $(filter %.bin,$^) >> $@

$(DISC_PATH)/story%.ext: $(RES_PATH)/gfx/story%.ext
	@cp $< $@
