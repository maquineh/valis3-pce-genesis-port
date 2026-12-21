/* Valis III Mega CD - shared definitions */

#ifndef VALIS3_SHARED_H
#define VALIS3_SHARED_H

#define FILE_IPX_MMD 0
#define FILE_GAME_MMD 1
#define FILE_STAGE1_MMD 2
#define FILE_STAGE2_MMD 3
#define FILE_STAGE2B_MMD 4
#define FILE_STAGE3A_MMD 5
#define FILE_STAGE2C_MMD 6
#define FILE_STAGE2A2_MMD 7
#define FILE_STAGE2C_GREEN_MMD 8
#define FILE_STAGE2C_B_MMD 9
#define FILE_STAGE4A_MMD 10
#define FILE_STAGE1A_MMD 11
#define FILE_STAGE4A_ALT_MMD 12
#define FILE_STAGE2_BOSS_MMD 20
#define FILE_PARTY_BIN 21
#define FILE_STAGE3B_MMD 22
#define FILE_STAGE4B_MMD 23
#define FILE_STAGE4C_MMD 24
#define FILE_STAGE5A_MMD 25
#define FILE_TOWER_MMD 26
#define FILE_TOWER2_MMD 27
#define FILE_PLANETS_MMD 28
#define FILE_STAGE4A2_MMD 29
#define FILE_STAGE4B2_MMD 30
#define FILE_STAGE4B3_MMD 31
#define FILE_STAGE4C2_MMD 32
#define FILE_STAGE4C3_MMD 33
#define FILE_CASTLE2_MMD 34
#define FILE_CASTLE3_MMD 35
#define FILE_TRIAL_MMD 36
#define FILE_LAKE_MMD 37
#define FILE_LAKE_CHAM_MMD 38
#define FILE_KEEP_CHAM_MMD 39
#define FILE_GROVE_CHAM_MMD 40
#define FILE_ENDING_FIRST 41
#define FILE_ENDING_LAST 44
#define FILE_ACT2 45
#define FILE_ACT3 46
#define FILE_ACT4 49
#define PARTY_RAM 0xff0800UL
#define PARTY_BYTES 47104

/* Story modules follow the existing save IDs. Only gameplay scenes go in BRAM. */
#define FILE_STORY_FIRST 13
#define FILE_STORY_LAST 19
#define STORY_OFFSET 0x2000

/* Stage 1 cinematic ticks stored in the existing v2 position fields. */
#define CITY_MOVIE_MEETING 12288
#define CITY_MOVIE_FALL 14336

/* Sub CPU commands */
#define CMD_LOAD_FILE 1
#define CMD_PLAY_CDDA 2
#define CMD_STOP_CDDA 3
#define CMD_READ_SCENE 4
#define CMD_WRITE_SCENE 5
#define CMD_WRITE_POSITION 6
#define CMD_REPEAT_CDDA 7
#define CMD_CHAM_VOICE 8
#define CMD_PLAY_ONCE 9
#define CMD_STORY_REFILL 10
#define CMD_PLAY_SFX 11
#define CMD_STAGE_INVENTORY 12
#define CMD_READ_INVENTORY 13

#define CITY_SFX_SWORD 0
#define CITY_SFX_JUMP 1
#define CITY_SFX_HIT 2
#define CITY_SFX_MAGIC 3
#define CITY_SFX_HURT 4
#define CITY_SFX_DEFEAT 7
#define CITY_SFX_ORB 8
#define CITY_SFX_EXPLOSION 9
#define CITY_SFX_WHIP 5
#define CITY_SFX_BOLT 6
#define CITY_SFX_ITEM CITY_SFX_MAGIC

/* Main CPU's otherwise unused command words carry transient module state. */
#define SCENE_RESUME_MARKER 0x5633
/* Live transition from the cartridge street into STG1A's meeting.
 * Uses the same one-shot command word as CONTINUE, without touching BRAM. */
#define CITY_MEETING_MARKER 0x5634
#define SCENE_SAVE_ERROR_MARKER 0x5345

#endif
