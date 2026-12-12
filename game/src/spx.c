#include "shared.h"
#include "city_sfx_lengths.h"
#include "cham_voice.h"
#include "scene_save_format.h"
#include <sub/bios.h>
#include <sub/cdrom.h>
#include <sub/gate_arr.h>
#include <sub/memmap.h>
#include <sub/bram.h>
#include <system.h>

void load_ipx();

extern void sp_fatal();

u16 cd_track_number;

/* Alternate two project-owned BRAM blocks so a failed update leaves the
 * previously valid checkpoint intact. Slot 0 is the legacy v1 file. */
static BramFileInfo const scene_files[2] = {
  {"VALIS3MCD1", 0, 1}, {"VALIS3MCD2", 0, 1}
};
static u8 scene_data[CHECKPOINT_BYTES];
static u8 saved_inventory[INVENTORY_BYTES], staged_inventory[INVENTORY_BYTES];
static u8 staged_chunks;
/* Save decoding shares scratch space on the Sub CPU's single command loop.
 * Keep the records off the BIOS stack, which is also used by CD interrupts. */
static SceneCheckpoint slot_records[2], pending_checkpoint, verified_checkpoint;

/* 0 = absent, 1 = valid checkpoint, 2 = occupied but not safe to overwrite. */
static int read_slot(u8 slot, SceneCheckpoint *record)
{
  BrmserchRes *found = bram_brmserch(scene_files[slot].filename);
  BrmreadRes *read;
  if (found == NULL) return 0;
  if (found->filesize != 1 || (u8)found->mode != 0) return 2;
  read = bram_brmread(scene_files[slot].filename, scene_data);
  /* The devkit wrapper omits A0/A1 and memory clobbers although BRMREAD
   * changes both address registers while copying the file. */
  asm volatile("" ::: "a0", "a1", "memory");
  if (!read->success || read->filesize != 1 || read->mode != 0) return 2;
  return checkpoint_decode(scene_data, record) ? 1 : 2;
}

static int init_bram(void)
{
  BrminitRes init;
  bram_brminit(&init);
  return init.status == SegaFormatted;
}

/* Caller initializes BRAM. v1 has no sequence. v2 and v3 share the counter. */
static int active_slot(SceneCheckpoint records[2], int states[2])
{
  states[0] = read_slot(0, &records[0]);
  states[1] = read_slot(1, &records[1]);
  if (states[0] != 1) return states[1] == 1 ? 1 : -1;
  if (states[1] != 1) return 0;
  if (records[0].version == 1) return records[1].version == 1 ? 0 : 1;
  if (records[1].version == 1) return 0;
  return checkpoint_newer(records[1].sequence, records[0].sequence) ? 1 : 0;
}

static void read_scene(void)
{
  int states[2], active;
  *ga_reg_comstat1 = *ga_reg_comstat2 = *ga_reg_comstat3 = *ga_reg_comstat4 = 0;
  if (!init_bram()) return;
  active = active_slot(slot_records, states);
  if (active < 0) return;
  const SceneCheckpoint *record = &slot_records[active];
  *ga_reg_comstat1 = record->scene;
  *ga_reg_comstat2 = record->x;
  *ga_reg_comstat3 = record->y;
  *ga_reg_comstat4 = record->has_position;
  inventory_encode(saved_inventory, &record->items);
}

static void stage_inventory(u16 chunk)
{
  if (chunk >= INVENTORY_CHUNKS) return;
  u8 *p = staged_inventory + chunk * INVENTORY_CHUNK_BYTES;
  inventory_write_word(p, *ga_reg_comcmd2);
  inventory_write_word(p + 2, *ga_reg_comcmd3);
  inventory_write_word(p + 4, *ga_reg_comcmd6);
  inventory_write_word(p + 6, *ga_reg_comcmd7);
  staged_chunks |= 1 << chunk;
}

static void read_inventory(u16 chunk)
{
  if (chunk >= INVENTORY_CHUNKS) return;
  const u8 *p = saved_inventory + chunk * INVENTORY_CHUNK_BYTES;
  *ga_reg_comstat1 = inventory_read_word(p);
  *ga_reg_comstat2 = inventory_read_word(p + 2);
  *ga_reg_comstat3 = inventory_read_word(p + 4);
  *ga_reg_comstat4 = inventory_read_word(p + 6);
}

/* Never format BRAM or overwrite occupied slots we cannot authenticate. */
static u16 write_scene(u16 scene, u16 has_position, u16 x, u16 y)
{
  SceneCheckpoint *value = &pending_checkpoint;
  const SceneCheckpoint *verified = &verified_checkpoint;
  int states[2], active, target;
  u8 received = staged_chunks;
  staged_chunks = 0;
  if (received != (1 << INVENTORY_CHUNKS) - 1 ||
      !inventory_decode(staged_inventory, &value->items)) return 0;
  if (scene > 255 || !checkpoint_screens((u8)scene) || has_position > 1 ||
      (has_position && !checkpoint_valid_position((u8)scene, x, y))) return 0;
  if (!init_bram()) return 0;
  active = active_slot(slot_records, states);
  target = active < 0 ? (states[0] == 0 ? 0 : 1) : 1 - active;
  if (states[target] == 2) return 0;
  value->scene = (u8)scene;
  value->has_position = (u8)has_position;
  value->x = has_position ? x : 0;
  value->y = has_position ? y : 0;
  value->sequence = active < 0 ? 1 : (u16)(slot_records[active].sequence + 1);
  value->version = CHECKPOINT_VERSION;
  checkpoint_encode(scene_data, value);
  asm volatile("" ::: "memory");
  if (!bram_brmwrite(&scene_files[target], scene_data)) return 0;
  asm volatile("" ::: "a0", "a1", "memory");
  if (read_slot((u8)target, &verified_checkpoint) != 1 || verified->version != CHECKPOINT_VERSION ||
      verified->sequence != value->sequence || verified->scene != value->scene ||
      verified->has_position != value->has_position || verified->x != value->x || verified->y != value->y)
    return 0;
  for (u8 i = 0; i < INVENTORY_BYTES; ++i)
    if (scene_data[CHECKPOINT_INVENTORY_OFFSET + i] != staged_inventory[i]) return 0;
  return 1;
}

char const * const filenames[] = {
  "IPX.MMD;1", "GAME.MMD;1", "STAGE1.MMD;1", "STAGE2.MMD;1", "STAGE2B.MMD;1",
  "STAGE3A.MMD;1", "STAGE2C.MMD;1", "STAGE2A2.MMD;1", "STAGE2CG.MMD;1",
  "STAGE2CB.MMD;1", "STAGE4A.MMD;1", "STAGE1A.MMD;1", "STAGE4AX.MMD;1",
  "STORY06.MMD;1", "STORY07.MMD;1", "STORY08.MMD;1", "STORY09.MMD;1",
  "STORY10.MMD;1", "STORY11.MMD;1", "STORY12.MMD;1", "STG2BOSS.MMD;1"};

extern const u8 city_sfx_data[];

/* The packed effects occupy CITY_SFX_BANKS banks; the player voice follows.
 * Upload once during boot, before any module can request an effect. Scenes
 * entered through CONTINUE need the bank even when they do not start CD-DA.
 * Samples loop on a silent 0x80 byte followed by an 0xFF loop marker.
 * The resident resource is lossless Huffman/XOR packed to fit below BRAM;
 * decode directly to PCM RAM at boot, before either channel is enabled. */
static void prepare_city_sfx(void)
{
  const u16 *counts = (const u16 *)city_sfx_data;
  const u8 *values = city_sfx_data + 32;
  const u8 *p = city_sfx_data + 288;
  u8 previous = 0, packed = 0, mask = 0;
  for (u8 bank = 0; bank < CITY_SFX_BANKS; ++bank) {
    *PCM_CTRL = WAVEBANK(bank);
    volatile u8 *dest = (volatile u8 *)(_PCM_RAM + 1);
    for (u16 i = 0; i < CITY_SFX_BANK_BYTES; ++i) {
      u16 code = 0, first = 0, index = 0;
      for (u8 bits = 1; bits < 16; ++bits) {
        if (!mask) { packed = *p++; mask = 0x80; }
        code = (code << 1) | !!(packed & mask);
        mask >>= 1;
        u16 count = counts[bits];
        if (code < first + count) {
          previous ^= values[index + code - first];
          break;
        }
        index += count;
        first = (first + count) << 1;
      }
      *dest = previous;
      dest += 2;
    }
  }
}

static void play_city_sfx(u16 id)
{
  if (id >= CITY_SFX_COUNT) return;
  const u16 pitch = 694; /* 11,025 Hz at the 32,552 Hz PCM clock. */
  u16 start = city_sfx_offsets[id];
  u16 loop = (u16)(start + city_sfx_lengths[id]);
  /* ST reloads the playback address only while the channel is disabled.
   * Keep the voice on channel 1 running, then retrigger channel 2. */
  *PCM_CDISABLE = 0xfe;
  *PCM_CTRL = CHANNEL(2);
  *PCM_ENV = 0xff;
  *PCM_PAN = 0xff;
  *PCM_FDL = (u8)pitch;
  *PCM_FDH = pitch >> 8;
  *PCM_LSL = (u8)loop;
  *PCM_LSH = loop >> 8;
  *PCM_ST = start >> 8;
  *PCM_CDISABLE = 0xfc;
}

static const u16 *story_tail;
static char tail_name[] = "STORY00.EXT;1";

/* Banks 1..3 are free above the SPX code and BRAM buffers. Read ahead while
 * the drive is in data mode, then serve later pages entirely from RAM. */
static void prepare_story(u16 module)
{
  const u16 *header = (const u16 *)(WORD_RAM_2M + STORY_OFFSET);
  if (!header[2]) return;
  const char *name = filenames[module];
  tail_name[5] = name[5];
  tail_name[6] = name[6];
  story_tail = (const u16 *)PRG_RAM_BANK2;
  if (!load_file(CDROM_LOAD_CDC, tail_name, (u8 *)story_tail)) sp_fatal();
}

// It's a good idea to put SPX's main in .init to ensure it's at the very start
// of the code, since we jump to where we expect it to be in memory
void main()
{
  enable_interrupts();
  *PCM_CDISABLE = 0xff;
  prepare_city_sfx();
  register u16 command, param1;
  do
  {

    do
    {
      command = *ga_reg_comcmd0;
    } while (command == 0);

    if (command != *ga_reg_comcmd0)
      continue;

    param1 = *ga_reg_comcmd1;

    switch (command)
    {

      // load MMD
      case CMD_LOAD_FILE:
        *PCM_CDISABLE = 0xff;
        if (!load_file(CDROM_LOAD_CDC, filenames[param1], (u8 *)WORD_RAM_2M)) sp_fatal();
        if (param1 >= FILE_STORY_FIRST && param1 <= FILE_STORY_LAST) prepare_story(param1);
        grant_2m();
        break;

      // play CD audio track (0 = stop)
      case CMD_PLAY_CDDA:
        cd_track_number = param1;
        if (cd_track_number == 0)
          bios_msc_stop();
        else
          bios_msc_play(&cd_track_number);
        break;

      case CMD_STORY_REFILL: {
        u16 words = *story_tail++;
        u16 *dest = (u16 *)(WORD_RAM_2M + STORY_OFFSET);
        while (words--) *dest++ = *story_tail++;
        grant_2m();
        break;
      }

      case CMD_PLAY_ONCE:
        cd_track_number = param1;
        asm volatile("" ::: "memory");
        bios_msc_play1(&cd_track_number);
        break;

      case CMD_STOP_CDDA:
        bios_msc_stop();
        break;

      case CMD_REPEAT_CDDA:
        prepare_city_voice();
        cd_track_number = param1;
        asm volatile("" ::: "memory");
        bios_msc_playr(&cd_track_number);
        break;

      case CMD_CHAM_VOICE:
        play_city_voice();
        break;

      case CMD_PLAY_SFX:
        play_city_sfx(param1);
        break;

      case CMD_READ_SCENE:
        read_scene();
        break;

      case CMD_STAGE_INVENTORY:
        stage_inventory(param1);
        break;

      case CMD_READ_INVENTORY:
        read_inventory(param1);
        break;

      case CMD_WRITE_SCENE:
        *ga_reg_comstat1 = write_scene(param1, 0, 0, 0);
        break;

      case CMD_WRITE_POSITION:
        *ga_reg_comstat1 = write_scene(param1, 1, *ga_reg_comcmd2, *ga_reg_comcmd3);
        break;

      default:
        break;
    }

    /* Signal completion, then wait until the main CPU acknowledges it.
     * Both ip.s and ipx.c wait for the status to return to zero before
     * taking Word RAM; leaving it set deadlocks the very first module load. */
    *ga_reg_comstat0 = command;
    while (*ga_reg_comcmd0 != 0)
      asm("nop");
    *ga_reg_comstat0 = 0;

  } while (1);
}
