/* STG1A runtime maps and measured PCE player motion for areas 1, 2 and 4. */
#include "captured_window.h"
#include "stage1a_state_assets.h"
#include "stage1a_event_assets.h"
#include "stage1a_room1_walk.h"
#include "stage1a_room2_actor_replay.h"
#include "stage1a_room2_late_event_assets.h"
#include "stage1a_room2_early_event_assets.h"
#include "stage1a_action_assets.h"
#include "stage1a_room2_script_assets.h"
#include "stage1a_room2_script_sprites.h"
#include "stage1a_room2_native_assets.h"
#include "stage1a_type2_assets.h"
#include "stage1a_combat.h"

extern u8 next_module;

/* Freestanding m68k builds may lower short structure copies to memcpy. */
void *memcpy(void *dst,const void *src,__SIZE_TYPE__ n)
{
  volatile u8 *out=dst;
  const u8 *in=src;
  while (n--) *out++=*in++;
  return dst;
}
extern u8 res_stage1a_state_tiles[], res_window_player[];
extern u8 res_stage1a_room2_native_maps[], res_stage1a_room2_native_tiles[];
extern u8 res_stage1a_room2_native_intro[], res_stage1a_room2_native_scroll[];
extern u8 res_stage1a_room2_native_colors[], res_stage1a_clock_tiles[];
extern u8 res_stage1a_room2_native_hud_tiles[], res_stage1a_room2_native_hud_maps[];
extern u8 res_stage1a_room2_script_intro_pal[];
extern u8 res_stage1a_room2_native_pal_late[];
extern u8 res_stage1a_room1_event_tiles[];
extern const u8 res_stage1a_room1_walk_tiles[];
extern const u8 res_stage1a_room1_type18_pal[];
extern u8 res_stage1a_room2_event_tiles[];
extern u8 res_stage1a_room2_early_event_tiles[];
extern u8 res_stage1a_room2_late_event_tiles[];
extern u8 res_stage1a_action_sprites[];
extern u8 res_roof_bursts[];
extern u8 res_stage1a_room0_stream_map[];
extern u8 res_stage1a_room0_pal[], res_stage1a_room1_pal[];
extern u8 res_stage1a_room2_pal[], res_stage1a_room3_pal[];
extern u8 res_stage1a_room3_type2_pal[];
extern u8 res_stage1a_room1_map[];
_Static_assert(STAGE1A_ROOM0_STREAM_COLS>0,"Opening map requires streaming");

extern u8 res_stage1a_room0_hud[], res_stage1a_room1_hud[];
extern u8 res_stage1a_room2_hud[], res_stage1a_room3_hud[];

u32 stage1a_saved_stack_pointer;

static u8 *room_palettes[STAGE1A_ROOM_COUNT] = {
  res_stage1a_room0_pal, res_stage1a_room1_pal,
  res_stage1a_room2_pal, res_stage1a_room3_pal
};
static u8 *room_maps[STAGE1A_ROOM_COUNT] = {
  0, res_stage1a_room1_map,
  0, 0 /* Native room 2 and streamed room 3 bypass bios_load_map. */
};
static u8 *room_huds[STAGE1A_ROOM_COUNT] = {
  res_stage1a_room0_hud, res_stage1a_room1_hud,
  res_stage1a_room2_hud, res_stage1a_room3_hud
};
#define STAGE1A_H40_SAT_ADDR 0xB800
#define STAGE1A_HSCROLL_ADDR 0xBC00
#define STAGE1A_ROOM2_WINDOW_ADDR 0xB000
/* With 32-row planes the upper half of Plane B's 8 KiB bank is free. */
#define STAGE1A_WINDOW_ADDR 0xF000
#define STAGE1A_CLOCK_BASE 1452
#if STAGE1A_ROOM2_NATIVE_HUD_SECOND_BASE + STAGE1A_ROOM2_NATIVE_HUD_TILE_COUNT - STAGE1A_ROOM2_NATIVE_HUD_FIRST_COUNT > STAGE1A_CLOCK_BASE || \
    STAGE1A_TYPE2_TILE_BASE + STAGE1A_TYPE2_TILE_COUNT > STAGE1A_CLOCK_BASE || \
    (STAGE1A_CLOCK_BASE + 20) * 32 > STAGE1A_H40_SAT_ADDR
#error "STG1A TIME tiles overlap the HUD, sprites or SAT"
#endif
/* The megadev VDP_PL_H64 macro sets bit 3; register 16 uses bits 4-5. */
#define STAGE1A_VDP_PL_H64 0x10
#define STAGE1A_ROOM1_WALK_TILE_BASE (STAGE1A_EVENT_TILE_BASE + STAGE1A_ROOM1_EVENT_TILE_COUNT)
#define STAGE1A_ROOM3_WALK_TILE_BASE STAGE1A_EVENT_TILE_BASE

/* Area 2's contiguous event bank must fit between the base patterns and
 * the first VDP table in the H40 layout. The end address is exclusive. */
#if STAGE1A_EVENT_TILE_BASE < STAGE1A_STATE_TILE_COUNT + 4 * 48 + 1
#error "STG1A area 2 event tiles overlap the base patterns"
#endif
#if STAGE1A_ROOM1_WALK_TILE_BASE + STAGE1A_ROOM1_WALK_TILE_COUNT > STAGE1A_ROOM1_HUD_BASE || \
    STAGE1A_ROOM1_HUD_BASE + STAGE1A_ROOM1_HUD_COUNT > STAGE1A_CLOCK_BASE
#error "STG1A area 2 HUD overlaps the walk or clock tiles"
#endif
#if STAGE1A_ROOM3_WALK_TILE_BASE + STAGE1A_ROOM1_WALK_TILE_COUNT > STAGE1A_ACTION_TILE_BASE
#error "STG1A area 4 player tiles overlap the action bank"
#endif

#if STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_BASE + STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_COUNT > STAGE1A_ROOM2_LATE_TYPE22_VDP_BASE
#error "STG1A area 3 intro sprites overlap the Type 22 bank"
#endif
#if (STAGE1A_ROOM2_LATE_TYPE22_VDP_BASE + STAGE1A_ROOM2_LATE_TYPE22_VDP_CAPACITY) * 32 > STAGE1A_H40_SAT_ADDR
#error "STG1A area 3 Type 22 tiles overlap the VDP tables"
#endif

#define STAGE1A_ROOM0_EXIT_X 752
#define STAGE1A_ROOM1_EXIT_Y 368
#define STAGE1A_ROOM1_WALL_X 155
#define STAGE1A_ROOM1_WALL_Y 248
#define STAGE1A_ROOM1_TYPE17_SWAP_UPDATE 87
#define STAGE1A_ROOM1_TYPE18_START_UPDATE 216
#define STAGE1A_ROOM1_TYPE18_HIDE_UPDATE 302
#define STAGE1A_ROOM1_TYPE18_STOP_UPDATE 412
#define STAGE1A_ROOM0_CAMERA_MAX 512
#define STAGE1A_ROOM3_WALL_X 2032
#define STAGE1A_ROOM3_CAMERA_LEFT 112
#define STAGE1A_ROOM3_CAMERA_RIGHT 143
#define STAGE1A_ROOM3_CAMERA_MAX 1728
#define STAGE1A_ROOM3_WALK_FIRST_TICK 23
#define STAGE1A_ROOM3_TYPE2_DRAW_Y_OFFSET 8
#define STAGE1A_PCE_JUMP_HOLD_MAX 19
#define STAGE1A_SAVE_MARK 0x8000
#if defined(VALIS3_PAL)
#define STAGE1A_ACTIVE_HEIGHT 240
#else
#define STAGE1A_ACTIVE_HEIGHT 224
#endif

static u16 stage1a_stream_base_column;
static u16 stage1a_room2_script_tick;
static u8 stage1a_room2_script_map_index;
static u8 stage1a_room2_script_pending_map_index = 0xFF;
static u16 stage1a_room2_script_active_map_base = BIOS_VDP_DEFAULT_PLANEA;
static u16 stage1a_room2_script_pending_map_base;
static u8 stage1a_room2_late_type22_loaded;
static u8 stage1a_room2_late_type19_frame;
static u8 stage1a_room2_late_type20_frame;
static u8 stage1a_room2_early_type19_frame;
static u8 stage1a_room2_early_type20_frame;
static u16 stage1a_room1_event_tick;
static u8 stage1a_room1_event_triggered;
static Stage1AFlyer stage1a_type2;
static Stage1AWave stage1a_wave, previous_wave;

typedef struct {
  s16 type19_y, type20_y, type22_y;
  u8 type19_frame, type20_frame, flags;
} Stage1ARoom2ActorReplay;

static void stage1a_room2_actor_replay_get(u16 update,
                                            Stage1ARoom2ActorReplay *actor)
{
  const Stage1ARoom2ActorReplayPacked *packed =
    &stage1a_room2_actor_replay[update];
  actor->type19_y = (s16)packed->type19_y_plus32 - 32;
  actor->type20_y = packed->type20_y_low |
    (((u16)packed->type20_frame_hi_y20 & 0x80) << 1);
  actor->type22_y = packed->type22_y_low |
    (((u16)packed->type19_frame_hi_y22 & 0x80) << 1);
  actor->type19_frame = packed->type19_frame_hi_y22 & 0x7F;
  actor->type20_frame = packed->type20_frame_hi_y20 & 0x7F;
  actor->flags = packed->flags;
}

static const u16 stage1a_player_spawn_x[STAGE1A_ROOM_COUNT] = {
  32, 32, 160, 32
};
static const u16 stage1a_player_spawn_y[STAGE1A_ROOM_COUNT] = {
  208, 208, 64, 208
};
typedef struct {
  u8 room, object_type, animation_id, frame, sequence_pos, animation_tick;
  u8 spawn_delay, anchor_y_fraction;
  u16 anchor_x;
  u32 anchor_y;
  u8 motion_started, motion_half_tick, anchor_x_fraction;
  s16 velocity_x_q4, velocity_y_q4;
} Stage1AEventObject;

enum { STAGE1A_TYPE17_EVENT, STAGE1A_TRANSFORM_EVENT, STAGE1A_EVENT_OBJECT_COUNT = 5 };
static const Stage1AEventObject stage1a_room1_initial_events[] = {
  {1, 17, 44, 101, 0, 0, 0, 0, 120, 200, 0, 0, 0, 0, 0},
  /* Type 16 first appears on area-2 source update two. */
  {1, 16, 46, 111, 0, 0, 2, 0, 246, 138, 0, 0, 8, -24, 31}
};
static Stage1AEventObject stage1a_events[STAGE1A_EVENT_OBJECT_COUNT] = {
  [2] = {2, 22, 51, 125, 0, 0, 0, 0, 72, 24, 0, 0, 0, 0, 0},
  {2, 19, 30, 50, 0, 0, 0, 0, 168, 24, 0, 0, 0, 0, 0},
  {2, 20, 31, 52, 0, 0, 0, 0, 168, 280, 0, 0, 0, 0, 0}
};

#if defined(VALIS3_PAL)
static vdp_reg const stage1a_display_registers[] = {
  VDP_REG_MODE2 | VDP_MD_DISPLAY_MODE | VDP_PAL_VIDEO |
    VDP_DMA_ENABLE | VDP_VBLANK_ENABLE,
  VDP_REG_MODE4 | VDP_MASK_WIDTH_40CELL | VDP_MASK_INTERLACE_NONE,
  VDP_REG_PL_SIZE | VDP_PL_W64 | VDP_PL_H32,
  0
};
#else
static vdp_reg const stage1a_display_registers[] = {
  VDP_REG_MODE2 | VDP_MD_DISPLAY_MODE |
    VDP_DMA_ENABLE | VDP_VBLANK_ENABLE,
  VDP_REG_MODE4 | VDP_MASK_WIDTH_40CELL | VDP_MASK_INTERLACE_NONE,
  VDP_REG_PL_SIZE | VDP_PL_W64 | VDP_PL_H32,
  0
};
#endif

static const Stage1AEventSequence *stage1a_event_sequence(u8 object_type,
                                                          u8 animation_id)
{
  for (u8 i = 0; i < STAGE1A_EVENT_SEQUENCE_COUNT; ++i)
    if (stage1a_event_sequences[i].object_type == object_type &&
        stage1a_event_sequences[i].animation_id == animation_id)
      return &stage1a_event_sequences[i];
  return (const Stage1AEventSequence *)0;
}

static const Stage1AEventFrame *stage1a_event_frame(u8 room,
                                                     u8 object_type,
                                                     u8 frame_id)
{
  for (u8 i = 0; i < STAGE1A_EVENT_FRAME_COUNT; ++i) {
    const Stage1AEventFrame *frame = &stage1a_event_frames[i];
    if (frame->room == room && frame->object_type == object_type &&
        frame->frame == frame_id)
      return frame;
  }
  return (const Stage1AEventFrame *)0;
}

static s16 stage1a_integrate_q4(s16 velocity_q4, u8 *fraction)
{
  s16 accumulated = (s16)*fraction + velocity_q4;
  s16 pixels = accumulated / 16;
  s16 remainder = accumulated % 16;
  if (remainder < 0) {
    --pixels;
    remainder += 16;
  }
  *fraction = (u8)remainder;
  return pixels;
}

static void stage1a_update_event_objects(u8 room)
{
  /* Area 3 uses the separate source SAT replay. */
  if (room != 1 || stage1a_room1_event_tick == STAGE1A_ROOM1_TYPE18_STOP_UPDATE)
    return;

  if (++stage1a_room1_event_tick == STAGE1A_ROOM1_TYPE18_START_UPDATE) {
    stage1a_events[STAGE1A_TYPE17_EVENT].frame = 0xFF;
    /* The new sprite's source SAT top is Y=8, with origin Y=-16. */
    stage1a_events[STAGE1A_TRANSFORM_EVENT] = (Stage1AEventObject){
      .room = 1, .object_type = 18, .animation_id = 31, .frame = 52,
      .anchor_x = 184, .anchor_y = 24
    };
    bios_load_pal_update((const Palette *)res_stage1a_room1_type18_pal);
    return;
  }

  u16 type16_previous_x = 0;
  u8 type16_previous_x_fraction = 0;
  u32 type16_previous_y = 0;
  u8 type16_previous_y_fraction = 0;
  u8 type16_previous_found = 0;
  if (room == 1 && !stage1a_room1_event_triggered) {
    for (u8 i = 0; i < STAGE1A_EVENT_OBJECT_COUNT; ++i) {
      Stage1AEventObject *object = &stage1a_events[i];
      if (object->room != 1 || object->object_type != 16) continue;
      type16_previous_x = object->anchor_x;
      type16_previous_x_fraction = object->anchor_x_fraction;
      type16_previous_y = object->anchor_y;
      type16_previous_y_fraction = object->anchor_y_fraction;
      type16_previous_found = 1;
      break;
    }
  }

  for (u8 i = 0; i < STAGE1A_EVENT_OBJECT_COUNT; ++i) {
    Stage1AEventObject *object = &stage1a_events[i];
    if (object->room != room || object->frame == 0xFF) continue;
    if (object->spawn_delay && --object->spawn_delay) continue;

    if (room == 1 && object->object_type == 17 &&
        stage1a_room1_event_triggered) {
      for (u8 j = 0; j < STAGE1A_EVENT_OBJECT_COUNT; ++j) {
        Stage1AEventObject *type16 = &stage1a_events[j];
        if (type16->room != 1 || type16->object_type != 16) continue;
        object->anchor_x = type16->anchor_x;
        object->anchor_x_fraction = type16->anchor_x_fraction;
        object->anchor_y = type16->anchor_y;
        object->anchor_y_fraction = type16->anchor_y_fraction;
        break;
      }
    }

    if (object->object_type == 16) {
      /* Type 16 enters on update two. It travels up-left with X=-24/16 and
       * Y=31/16, with Y losing one Q4 unit every two updates. At update 87 it
       * turns up-right: X=40/16 then loses one Q4 unit every two updates,
       * while Y remains -24/16. */
      if (!object->motion_started) {
        object->motion_started = 1;
      } else {
        s16 dx = stage1a_integrate_q4(object->velocity_x_q4,
                                      &object->anchor_x_fraction);
        s16 dy = stage1a_integrate_q4(object->velocity_y_q4,
                                      &object->anchor_y_fraction);
        object->anchor_x = (u16)(object->anchor_x + dx);
        object->anchor_y += dy;
        if (++object->motion_half_tick >= 2) {
          object->motion_half_tick = 0;
          if (stage1a_room1_event_triggered) {
            if (object->velocity_x_q4 > 0) --object->velocity_x_q4;
          } else if (object->velocity_y_q4 > 0) {
            --object->velocity_y_q4;
          }
        }
      }
    } else if (object->object_type == 18) {
      if (object->velocity_y_q4 < 40) object->velocity_y_q4 += 8;
      object->anchor_y += stage1a_integrate_q4(object->velocity_y_q4,
                                             &object->anchor_y_fraction);
    }

    const Stage1AEventSequence *sequence =
      stage1a_event_sequence(object->object_type, object->animation_id);
    if (!sequence || !sequence->step_count) continue;
    const Stage1AEventStep *step =
      &stage1a_event_steps[sequence->first_step + object->sequence_pos];
    if (step->duration_source_updates == 255) continue;
    if (++object->animation_tick < step->duration_source_updates) continue;

    object->animation_tick = 0;
    if (++object->sequence_pos >= sequence->step_count)
      object->sequence_pos = 0;
    step = &stage1a_event_steps[sequence->first_step + object->sequence_pos];
    object->frame = step->frame;
  }

  if (room == 1 && !stage1a_room1_event_triggered &&
      stage1a_room1_event_tick == STAGE1A_ROOM1_TYPE17_SWAP_UPDATE) {
    Stage1AEventObject *type16 = (Stage1AEventObject *)0;
    Stage1AEventObject *type17 = (Stage1AEventObject *)0;
    for (u8 i = 0; i < STAGE1A_EVENT_OBJECT_COUNT; ++i) {
      if (stage1a_events[i].room != 1) continue;
      if (stage1a_events[i].object_type == 16) type16 = &stage1a_events[i];
      if (stage1a_events[i].object_type == 17) type17 = &stage1a_events[i];
    }
    if (type16 && type17) {
      type17->animation_id = 45;
      type17->sequence_pos = 0;
      type17->animation_tick = 0;
      type17->frame = 102;
      /* The PCE copies Type 16's pre-move coordinate before its update-87
       * turn. Type 17 then follows Type 16 one source update behind. */
      type17->anchor_x = type16_previous_found
        ? type16_previous_x : type16->anchor_x;
      type17->anchor_x_fraction = type16_previous_found
        ? type16_previous_x_fraction : type16->anchor_x_fraction;
      type17->anchor_y = type16_previous_found
        ? type16_previous_y : type16->anchor_y;
      type17->anchor_y_fraction = type16_previous_found
        ? type16_previous_y_fraction : type16->anchor_y_fraction;
      type16->velocity_x_q4 = 40;
      type16->velocity_y_q4 = -24;
      stage1a_room1_event_triggered = 1;
    }
  }
}

static const Stage1ARoom2LateAsset *stage1a_room2_late_asset(
  u8 object_type, u8 frame_id);
static const Stage1ARoom2LateAsset *stage1a_room2_early_asset(
  u8 object_type, u8 frame_id);
static void stage1a_upload_word_ram_tiles(u16 tile_base, const u8 *tiles,
                                          u16 tile_count);

static void stage1a_draw_event_frame(u8 room, u8 object_type, u8 frame_id,
                                     s16 anchor_x, s16 anchor_y,
                                     u8 *next_slot)
{
  const Stage1AEventFrame *base_frame = (const Stage1AEventFrame *)0;
  const Stage1ARoom2LateFrame *late_frame =
    (Stage1ARoom2LateFrame *)0;
  const Stage1AEventChunk *base_chunks = stage1a_event_chunks;
  const Stage1ARoom2LateChunk *late_chunks = stage1a_room2_late_chunks;
  u16 first_chunk, chunk_count;
  u8 frame_width, frame_flip;
  s16 frame_origin_x, frame_origin_y;
  u16 tile_base;

  if (room == 2) {
    u8 late = stage1a_room2_script_tick >=
              STAGE1A_ROOM2_SCRIPT_SPRITE_PALETTE_RESTORE_UPDATE;
    const Stage1ARoom2LateFrame *frames = late ?
      stage1a_room2_late_frames : stage1a_room2_early_frames;
    u8 frame_count = late ? STAGE1A_ROOM2_LATE_FRAME_COUNT :
                            STAGE1A_ROOM2_EARLY_FRAME_COUNT;
    late_chunks = late ? stage1a_room2_late_chunks : stage1a_room2_early_chunks;
    for (u8 i = 0; i < frame_count; ++i) {
      const Stage1ARoom2LateFrame *candidate = &frames[i];
      if (candidate->object_type == object_type &&
          candidate->frame == frame_id) {
        late_frame = candidate;
        break;
      }
    }
    if (!late_frame) return;
    first_chunk = late_frame->first_chunk;
    chunk_count = late_frame->chunk_count;
    frame_width = late_frame->width;
    frame_flip = late_frame->horizontal_flip;
    frame_origin_x = late_frame->origin_x;
    frame_origin_y = late_frame->origin_y;
    const Stage1ARoom2LateAsset *asset = late ?
      stage1a_room2_late_asset(object_type, frame_id) :
      stage1a_room2_early_asset(object_type, frame_id);
    if (!asset) return;
    tile_base = asset->vdp_tile_base;
  } else {
    base_frame = stage1a_event_frame(room, object_type, frame_id);
    if (!base_frame) return;
    first_chunk = base_frame->first_chunk;
    chunk_count = base_frame->chunk_count;
    frame_width = base_frame->width;
    frame_flip = base_frame->horizontal_flip;
    frame_origin_x = base_frame->origin_x;
    frame_origin_y = base_frame->origin_y;
    tile_base = STAGE1A_EVENT_TILE_BASE;
  }

  for (u16 n = 0; n < chunk_count; ++n) {
    if (*next_slot >= 80) return;
    s16 chunk_x, chunk_y;
    u16 tile_offset;
    u8 chunk_width, chunk_height, palette_line;
    if (late_frame) {
      const Stage1ARoom2LateChunk *chunk =
        &late_chunks[first_chunk + n];
      chunk_x = chunk->x;
      chunk_y = chunk->y;
      tile_offset = chunk->tile_offset;
      chunk_width = chunk->width;
      chunk_height = chunk->height;
      palette_line = chunk->palette;
    } else {
      const Stage1AEventChunk *chunk =
        &base_chunks[first_chunk + n];
      chunk_x = chunk->x;
      chunk_y = chunk->y;
      tile_offset = chunk->tile_offset;
      chunk_width = chunk->width;
      chunk_height = chunk->height;
      palette_line = chunk->palette;
    }
    s16 chunk_screen_x = frame_flip
      ? frame_width - chunk_x - chunk_width : chunk_x;
    s16 origin_x = frame_flip
      ? -frame_origin_x - frame_width : frame_origin_x;
    s16 x = anchor_x + origin_x + chunk_screen_x;
    s16 y = anchor_y + frame_origin_y + chunk_y;
    if (x >= 256 || x + chunk_width <= 0 ||
        y >= STAGE1A_ACTIVE_HEIGHT || y + chunk_height <= 48)
      continue;

    u8 slot = *next_slot;
    if (slot) bios_sprlist[slot - 1].next = slot;
    bios_sprlist[slot].pos_x = 128 + x;
    bios_sprlist[slot].pos_y = 128 + y;
    bios_sprlist[slot].width = chunk_width / 8 - 1;
    bios_sprlist[slot].height = chunk_height / 8 - 1;
    bios_sprlist[slot].tile = tile_base + tile_offset;
    bios_sprlist[slot].palette = palette_line;
    bios_sprlist[slot].priority = y>=48;
    bios_sprlist[slot].h_flip = frame_flip;
    bios_sprlist[slot].v_flip = 0;
    bios_sprlist[slot].next = slot + 1;
    ++*next_slot;
  }
}

static const Stage1ARoom2LateAsset *stage1a_room2_late_asset(
  u8 object_type, u8 frame_id)
{
  for (u8 i = 0; i < STAGE1A_ROOM2_LATE_ASSET_COUNT; ++i) {
    const Stage1ARoom2LateAsset *asset = &stage1a_room2_late_assets[i];
    if (asset->object_type == object_type && asset->frame == frame_id)
      return asset;
  }
  return (const Stage1ARoom2LateAsset *)0;
}

static const Stage1ARoom2LateAsset *stage1a_room2_early_asset(
  u8 object_type, u8 frame_id)
{
  for (u8 i = 0; i < STAGE1A_ROOM2_EARLY_ASSET_COUNT; ++i) {
    const Stage1ARoom2LateAsset *asset = &stage1a_room2_early_assets[i];
    if (asset->object_type == object_type && asset->frame == frame_id)
      return asset;
  }
  return (const Stage1ARoom2LateAsset *)0;
}

static void stage1a_load_room2_late_asset(u8 object_type, u8 frame_id)
{
  const Stage1ARoom2LateAsset *asset =
    stage1a_room2_late_asset(object_type, frame_id);
  if (!asset) return;
  stage1a_upload_word_ram_tiles(asset->vdp_tile_base,
    res_stage1a_room2_late_event_tiles +
      (u32)asset->rom_tile_offset * 32,
    asset->tile_count);
}

static void stage1a_load_room2_early_event_frame(u8 object_type,
                                                 u8 frame_id)
{
  const Stage1ARoom2LateAsset *asset =
    stage1a_room2_early_asset(object_type, frame_id);
  if (!asset) return;
  stage1a_upload_word_ram_tiles(asset->vdp_tile_base,
    res_stage1a_room2_early_event_tiles + (u32)asset->rom_tile_offset * 32,
    asset->tile_count);
  if (object_type == 19)
    stage1a_room2_early_type19_frame = frame_id;
  else if (object_type == 20)
    stage1a_room2_early_type20_frame = frame_id;
}

static void stage1a_commit_room2_actor_tiles(void)
{
  if (!stage1a_room2_script_tick ||
      stage1a_room2_script_tick >= STAGE1A_ROOM2_ACTOR_REPLAY_COUNT) return;
  Stage1ARoom2ActorReplay actor;
  stage1a_room2_actor_replay_get(stage1a_room2_script_tick, &actor);
  if (stage1a_room2_script_tick <
      STAGE1A_ROOM2_SCRIPT_SPRITE_PALETTE_RESTORE_UPDATE) {
    if (actor.type19_frame &&
        actor.type19_frame != stage1a_room2_early_type19_frame)
      stage1a_load_room2_early_event_frame(19, actor.type19_frame);
    if ((actor.flags & STAGE1A_ROOM2_ACTOR_REPLAY_TYPE20_ACTIVE) &&
        actor.type20_frame != stage1a_room2_early_type20_frame)
      stage1a_load_room2_early_event_frame(20, actor.type20_frame);
    return;
  }

  if (!stage1a_room2_late_type22_loaded) {
    stage1a_load_room2_late_asset(22, 125);
    stage1a_room2_late_type22_loaded = 1;
  }
  if (actor.type19_frame != stage1a_room2_late_type19_frame) {
    if (actor.type19_frame != 50 && actor.type19_frame != 51)
      stage1a_load_room2_late_asset(19, actor.type19_frame);
    stage1a_room2_late_type19_frame = actor.type19_frame;
  }
  if ((actor.flags & STAGE1A_ROOM2_ACTOR_REPLAY_TYPE20_ACTIVE) &&
      actor.type20_frame != stage1a_room2_late_type20_frame) {
    if (actor.type20_frame != 52)
      stage1a_load_room2_late_asset(20, actor.type20_frame);
    stage1a_room2_late_type20_frame = actor.type20_frame;
  }
}

static void stage1a_draw_room2_actor_replay(u8 *next_slot)
{
  if (stage1a_room2_script_tick >= STAGE1A_ROOM2_ACTOR_REPLAY_COUNT) return;
  Stage1ARoom2ActorReplay replay;
  stage1a_room2_actor_replay_get(stage1a_room2_script_tick, &replay);
  const Stage1ARoom2ActorReplay *actor = &replay;
  /* Source SAT priority: Type 20, then Type 19, then Type 22. */
  if (actor->flags & STAGE1A_ROOM2_ACTOR_REPLAY_TYPE20_ACTIVE)
    stage1a_draw_event_frame(2, 20, actor->type20_frame,
      STAGE1A_ROOM2_TYPE20_SCREEN_X, actor->type20_y, next_slot);
  if (actor->type19_frame)
    stage1a_draw_event_frame(2, 19, actor->type19_frame,
      STAGE1A_ROOM2_TYPE19_SCREEN_X, actor->type19_y, next_slot);
  if (actor->type19_frame)
    stage1a_draw_event_frame(2, 22, 125,
      STAGE1A_ROOM2_TYPE22_SCREEN_X, actor->type22_y, next_slot);
}

static void stage1a_draw_event_sprites(u8 room, u8 *next_slot)
{
  if (room == 2) {
    stage1a_draw_room2_actor_replay(next_slot);
    return;
  }

  for (u8 i = 0; i < STAGE1A_EVENT_OBJECT_COUNT; ++i) {
    Stage1AEventObject *object = &stage1a_events[i];
    if (object->room != room || object->spawn_delay || object->frame == 0xFF)
      continue;
    if (object->object_type == 18 &&
        stage1a_room1_event_tick >= STAGE1A_ROOM1_TYPE18_HIDE_UPDATE) continue;
    if (object->anchor_y >= 32768UL) continue;
    stage1a_draw_event_frame(room, object->object_type, object->frame,
      (s16)object->anchor_x, (s16)object->anchor_y, next_slot);
  }
}

enum { STG1A_WAVE_LOWER_ASSET = 0, STG1A_WAVE_UPPER_ASSET = 1 };
/* The packed playfield starts below the six HUD rows. */
enum { STAGE1A_FIELD_TOP = 6 * 8 };

static void stage1a_draw_sprite(u16 tile, s16 left, s16 top, u8 width, u8 height,
                                u8 palette, u8 flip, u8 *next_slot)
{
  if (*next_slot >= 80 || left <= -(s16)width || left >= 320) return;
  u8 slot = (*next_slot)++;
  if (slot) bios_sprlist[slot - 1].next = slot;
  bios_sprlist[slot].pos_x = 128 + left;
  bios_sprlist[slot].pos_y = 128 + top;
  bios_sprlist[slot].width = width / 8 - 1;
  bios_sprlist[slot].height = height / 8 - 1;
  bios_sprlist[slot].tile = tile;
  bios_sprlist[slot].palette = palette;
  bios_sprlist[slot].priority = 1;
  bios_sprlist[slot].h_flip = flip;
  bios_sprlist[slot].v_flip = 0;
  bios_sprlist[slot].next = 0;
}

static void stage1a_draw_player_pieces(u16 tile_base, s16 x, s16 y,
                                        u8 pose, u8 flip, u8 *next_slot)
{
  const Stage1ARoom1WalkFrame *frame = &stage1a_room1_walk_frames[pose];
  for (u8 i = 0; i < frame->count; ++i) {
    const Stage1ARoom1WalkPiece *piece = &stage1a_room1_walk_pieces[frame->first + i];
    s16 offset_x = flip ? -piece->x - piece->width : piece->x;
    stage1a_draw_sprite(tile_base + piece->tile,
                        x + offset_x, y + piece->y,
                        piece->width, piece->height, 3, flip, next_slot);
  }
}

static void stage1a_draw_action_piece(const Stage1AActionAsset *asset, s16 left,
                                       s16 top, u8 flip, u8 *next_slot)
{
  stage1a_draw_sprite(STAGE1A_ACTION_TILE_BASE + asset->tile_offset, left, top,
                      asset->width, asset->height, asset->palette, flip, next_slot);
}

static void stage1a_draw_action_sprites(u8 frame, u16 x, u16 y, u16 camera_x,
                                        u8 flip, u8 *next_slot)
{
  if (frame >= STAGE1A_ACTION_FRAME_COUNT) return;
  const Stage1AActionFrame *action = &stage1a_action_frames[frame];
  for (u8 i = 0; i < action->item_count; ++i) {
    const Stage1AActionItem *item =
      &stage1a_action_items[action->first_item + i];
    if (frame < STAGE1A_ACTION_RUNDOWN_FRAME_FIRST && item->sprite_id <= STG1A_WAVE_UPPER_ASSET)
      continue;
    const Stage1AActionAsset *asset =
      &stage1a_action_assets[item->sprite_id];
    s16 left = (s16)x - (s16)camera_x +
      (flip ? -item->x - asset->width : item->x);
    /* PCE damage trace 318..363 faces left. The shared slide and
     * walk tiles face right. Only the dedicated hurt tiles have
     * the source's horizontal flip baked into their pixels. */
    if (item->sprite_id == 18 || item->sprite_id == 19) {
      asset = &stage1a_action_assets[31-item->sprite_id];
      stage1a_draw_action_piece(asset, left, (s16)y + item->y, flip, next_slot);
    } else if (item->sprite_id >= 21) {
      /* Item tiles 1216..1228 overlap the recovery frames. */
      static const u8 walk_offset[] = {32,40,56,64};
      stage1a_draw_sprite(STAGE1A_ROOM3_WALK_TILE_BASE+walk_offset[item->sprite_id-21],
                          left, (s16)y+item->y, asset->width, asset->height,3,flip,next_slot);
    } else stage1a_draw_action_piece(asset, left, (s16)y + item->y,
                                    item->sprite_id>=16 ? !flip : flip, next_slot);
  }
}

static void stage1a_draw_wave(const Stage1AWave *shot,u16 camera, u8 *next_slot)
{
  if (!shot->ticks) return;
  s16 left = shot->x - (s16)camera - 8;
  u8 flip = shot->dx < 0;
  if (shot->low) {
    stage1a_draw_sprite(1271, left, shot->y-16, 16, 32, 3, flip, next_slot);
    return;
  }
  stage1a_draw_action_piece(&stage1a_action_assets[STG1A_WAVE_LOWER_ASSET], left,
                            shot->y, flip, next_slot);
  stage1a_draw_action_piece(&stage1a_action_assets[STG1A_WAVE_UPPER_ASSET], left,
                            shot->y - 32, flip, next_slot);
}

#include "stage1a_roof.h"

static void stage1a_draw_type2(u16 camera, u8 *slot)
{
  Stage1AFlyer *e=&stage1a_type2;
  if (!e->active || !e->hp || (e->hit_timer&2)) return;
  s16 x=(e->x_q4>>4)-camera-16, y=(e->y_q4>>4)-40;
  u8 flip=e->motion.vx>0;
  switch (e->frame_index) {
    case 0: roof_piece_facing(ROOF_BAT_LAND,x,y,flip,slot); break;
    case 1: roof_piece_facing(ROOF_BAT,x,y,flip,slot); break;
    case 2: roof_piece_facing(ROOF_BAT_STEP,x,y,flip,slot); break;
    case 3: roof_piece_facing(ROOF_RISE,x,y,flip,slot); break;
    default: roof_piece_facing(ROOF_DIVE,x,y,flip,slot); break;
  }
}
#include "stage1a_magic.h"

/* Native capture descent27, death at 5511, fall from 5805 until
 * 6093, then Yuko approaches and crouches before the story cut. */
extern const u8 res_roof_rescue[];
/* Reveal each column below the HUD, even when only part of a tile
 * is visible. The upper and lower pieces are packed column first. */
static void rescue_fall_piece(u16 tile,s16 top,u8 height,u8 *slot)
{
  if (top+height<=48) return;
  if (top<48) {
    u8 cut=48-top;
    const u32 *src=(const u32 *)res_roof_rescue+(tile-644)*8;
    tile=1205; /* unused action tiles, only one piece crosses the HUD */
    vdp_ctrl_32=to_vdp_addr(tile*32)|VRAM_W;
    for (u8 col=0;col<2;col++) {
      for (u8 row=0;row<height;row++)
        vdp_data_32=row+cut<height ? src[row+cut] : 0;
      src+=height;
    }
    top=48;
  }
  stage1a_draw_sprite(tile,272,top,16,height,1,0,slot);
}

static void roof_rescue(s16 x,s16 y)
{
  hero=YUKO;
  hero_pending=255;
  roof_invul=roof_hurt=0;
  fire_age=cast_frame=0;
  stage1a_wave.ticks=previous_wave.ticks=0;
  /* Measured native explosion onsets relative to the fatal hit. */
  static const u16 blast[]={1,37,73,109,146,183,219,256,291};
  u8 next_blast=0,walk_tick=0;
  u16 t=0;
#ifdef VALIS3_PAL
  u16 phase=0;
#endif
  while (t<778) {
    bios_vblank_wait_default();
    if (bios_joy1_hit&PAD_START) break;
    u8 slot=0,left,walk;
    u8 steps=1;
#ifdef VALIS3_PAL
    /* Keep six separate DMA frames. Then advance the 59.82 Hz source
     * clock at 49.70 Hz, processing every cue but drawing only once. */
    phase+=101;
    if (t>=6 && phase>=497 && t<777) {
      phase-=497;
      steps=2;
    }
#endif
    do {
      ++t;
      roof_lights();
      if (next_blast<9 && t==blast[next_blast]) {
        engine_audio_command(CMD_PLAY_SFX,CITY_SFX_EXPLOSION);
        ++next_blast;
      }
      if (t==1) party_vblank();
      if (t==2) stage1a_upload_word_ram_tiles(644,res_roof_rescue,40);
      if (t==3) {
        vdp_ctrl_32=to_vdp_addr(32)|CRAM_W;
        const u16 *colors=(const u16 *)(res_roof_rescue+1280);
        for (u8 i=0;i<16;i++) vdp_data_16=colors[i];
      }
      if (t>=4 && t<=6)
        stage1a_upload_word_ram_tiles(1280+32*(t-4),res_roof_bursts+1024*(t-4),32);
      /* descent27 SAT 6093..6161. Turn on landing, then accelerate
       * through offsets 0,0,1,2,3,5,6,8 before kneeling beside Cham. */
      left=0;
      walk=0;
      if (t>=583) {
        u16 n=t-583;
        x=1888+(n<2?0:n<5?n-1:n>=66?96:(3*n-5)/2);
        walk=t<650;
      } else if (x!=1888 && t<294) {
        left=x>1888;
        walk=1;
        s16 speed=1+(t&1);
        if (x-1888<=speed && 1888-x<=speed) x=1888;
        else x+=left?-speed:speed;
      }
      if (!walk) walk_tick=0;
      else if (++walk_tick>44) walk_tick=1;
      if (y<208) y=y<205?y+3:208;
    } while (--steps);
    if (t>=650)
      stage1a_draw_sprite(668,x-1728-16,168,32,32,3,0,&slot);
    else
      stage1a_draw_player_pieces(STAGE1A_ROOM3_WALK_TILE_BASE,x-1728,y,
        stage1a_room1_walk_ticks[walk_tick],left,&slot);
    if (t>=7 && t<294) {
      static const s8 dx[]={-12,8,16,-8,0,-16,12,0};
      for (u8 j=0;j<3;j++) {
        u16 phase=t+8*j;
        stage1a_draw_sprite(1280+16*((phase%24)/4),
          roof_boss.x-1728-16+dx[(phase/24)&7],roof_boss.y-32-16*j,32,32,3,0,&slot);
      }
    } else if (t>=294 && t<582) {
      s16 top=8+((t-293)>>1);
      rescue_fall_piece(644,top,32,&slot);
      rescue_fall_piece(652,top+32,16,&slot);
    } else if (t>=582) {
      stage1a_draw_sprite(656,256,184,16,16,1,0,&slot);
      stage1a_draw_sprite(660,272,184,32,16,1,0,&slot);
    }
    bios_sprlist[slot-1].next=0;
    bios_copy_sprlist();
  }
}

static void stage1a_write_stream_column(const u8 *map, u16 columns,
                                       u16 rows, u16 world_column,
                                       u16 blank)
{
  u16 plane_column = world_column & 63;
  const u16 *stream = (const u16 *)map;
  u16 source_offset = world_column * rows;
  for (u8 row = 0; row < rows; ++row) {
    u16 entry = world_column < columns ? stream[source_offset + row] : blank;
    vdp_ctrl_32 = to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA +
                   VDP_PLANE_POS(plane_column, row, Width64)) | VRAM_W;
    vdp_data_16 = entry;
  }
}

static void stage1a_update_stream(u16 camera_x, u16 blank, const u8 *map, u16 cols, u16 rows)
{
  u16 camera_column = camera_x >> 3;
  while (stage1a_stream_base_column < camera_column) {
    stage1a_write_stream_column(map, cols, rows,
      stage1a_stream_base_column + 64, blank);
    ++stage1a_stream_base_column;
  }
  while (stage1a_stream_base_column > camera_column) {
    --stage1a_stream_base_column;
    stage1a_write_stream_column(map, cols, rows,
      stage1a_stream_base_column, blank);
  }
}

static u16 stage1a_camera_for_room0(u16 world_x)
{
  if (world_x <= 143) return 0;
  u16 camera = world_x - 143;
  return camera > STAGE1A_ROOM0_CAMERA_MAX ?
    STAGE1A_ROOM0_CAMERA_MAX : camera;
}

static u16 stage1a_camera_for_room3(u16 world_x, u16 camera_x)
{
  /* The PCE trace keeps Valis in a 112-143 pixel horizontal dead zone. */
  u16 screen_x = world_x > camera_x ? world_x - camera_x : 0;
  if (screen_x > STAGE1A_ROOM3_CAMERA_RIGHT)
    camera_x = world_x - STAGE1A_ROOM3_CAMERA_RIGHT;
  else if (screen_x < STAGE1A_ROOM3_CAMERA_LEFT)
    camera_x = world_x > STAGE1A_ROOM3_CAMERA_LEFT ?
      world_x - STAGE1A_ROOM3_CAMERA_LEFT : 0;
  return camera_x > STAGE1A_ROOM3_CAMERA_MAX ?
    STAGE1A_ROOM3_CAMERA_MAX : camera_x;
}

static void stage1a_run_down_step(u16 *x, u8 flip)
{
  /* The supplied source trace is right-facing; reverse-facing is inferred. */
  if (flip) {
    *x = *x > 2 ? *x - 2 : 0;
  } else {
    *x += 2;
    if (*x > STAGE1A_ROOM3_WALL_X) *x = STAGE1A_ROOM3_WALL_X;
  }
}

static void stage1a_set_scroll(u16 camera_x)
{
  /* Write the Plane A word directly; the BIOS DMA path left $BC00 unchanged. */
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(STAGE1A_HSCROLL_ADDR) | VRAM_W;
  vdp_data_16 = (u16)-camera_x;
}

static void stage1a_set_vertical_scroll(s16 scroll_y)
{
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = VSRAM_W;
  vdp_data_16 = (u16)scroll_y; /* Plane A carries the playfield. */
  vdp_data_16 = 0;
}

static void stage1a_write_room2_script_map(u8 map_index, u16 map_base,
                                           u8 previous_index)
{
  const u16 *indexes = (const u16 *)res_stage1a_room2_native_maps +
    (u16)map_index * 64;
  const u16 *previous = (const u16 *)res_stage1a_room2_native_maps +
    (u16)(previous_index == 0xFF ? 0 : previous_index) * 64;
  const u8 *rows = res_stage1a_room2_native_maps +
    STAGE1A_ROOM2_NATIVE_ROW_INDEX_BYTES;
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  for (u8 row = 0; row < 64; ++row) {
    if (previous_index != 0xFF && indexes[row] == previous[row]) continue;
    const u32 *map = (const u32 *)(rows + (u32)indexes[row] * 80);
    vdp_ctrl_32 = to_vdp_addr(map_base +
      VDP_PLANE_POS(0, row, Width64)) | VRAM_W;
    for (u8 column = 0; column < STAGE1A_ROOM_COLS / 2; ++column)
      vdp_data_32 = *map++;
  }
}

/* The Window takes over the HUD during the script. Preload both digit
 * banks so switching palettes requires only three name table writes. */
#include "hud_ink.h"
static u16 clock_displayed;

static void stage1a_draw_clock(u8 room, u8 late)
{
  u16 seconds = (u16)(campaign_clock + CLOCK_HZ - 1) / CLOCK_HZ;
  u16 base = STAGE1A_CLOCK_BASE + (late ? 10 : 0);
  u16 line = 0x8000 | (u16)stage1a_clock_lines[late ? 4 : room] << 13;
  u16 addr = room == 2 ? STAGE1A_ROOM2_WINDOW_ADDR : STAGE1A_WINDOW_ADDR;
  if (room==0 || room==3) line=0xe000;
  clock_displayed = seconds;
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(addr + 54 + ((room==1 || room==2)?256:512)) | VRAM_W;
  vdp_data_16 = line | (base + seconds / 100);
  vdp_data_16 = line | (base + seconds / 10 % 10);
  vdp_data_16 = line | (base + seconds % 10);
}

static void stage1a_write_room2_native_hud(u8 late)
{
  const u32 *map = (const u32 *)(res_stage1a_room2_native_hud_maps +
                                 (late ? 6 * 40 * 2 : 0));
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  for (u8 row = 0; row < 6; ++row) {
    vdp_ctrl_32 = to_vdp_addr(STAGE1A_ROOM2_WINDOW_ADDR + row*64) | VRAM_W;
    for (u8 column = 0; column < 16; ++column)
      vdp_data_32 = *map++|0x80008000UL;
    map+=4;
  }
  stage1a_draw_clock(2, late);
}

static void stage1a_set_room2_native_scroll(u16 tick)
{
  u16 scroll = ((const u16 *)res_stage1a_room2_native_scroll)[tick];
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = VSRAM_W;
  vdp_data_16 = scroll;
  vdp_data_16 = scroll;
}

static void stage1a_set_room2_native_colors(u16 tick)
{
  u8 intro = tick < STAGE1A_ROOM2_SCRIPT_SPRITE_PALETTE_RESTORE_UPDATE;
  const u16 *colors = (const u16 *)(res_stage1a_room2_native_colors + STAGE1A_ROOM2_SCRIPT_DURATION + 1) +
                      res_stage1a_room2_native_colors[tick] * STAGE1A_ROOM2_NATIVE_COLOR_COUNT;
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  u8 count = intro ? sizeof(stage1a_room2_intro_color_slots) : STAGE1A_ROOM2_NATIVE_COLOR_COUNT;
  for (u8 i = 0; i < count; ++i) {
    u8 slot = intro ? stage1a_room2_intro_color_slots[i] : stage1a_room2_native_color_slots[i];
    u16 word = colors[intro ? (i & 1) : i];
    bios_palette[slot] = word;
    vdp_ctrl_32 = to_vdp_addr(slot * 2) | CRAM_W;
    vdp_data_16 = word;
  }
}

static void stage1a_set_plane_a_base(u16 map_base)
{
  vdp_ctrl_16 = VDP_REG_PLA_ADDR | ((map_base >> 10) & 0x38);
}

static void stage1a_set_plane_b_base(u16 map_base)
{
  vdp_ctrl_16 = VDP_REG_PLB_ADDR | ((map_base >> 13) & 0x0F);
}

static void stage1a_restore_default_plane_bases(void)
{
  stage1a_set_plane_a_base(BIOS_VDP_DEFAULT_PLANEA);
  stage1a_set_plane_b_base(BIOS_VDP_DEFAULT_PLANEB);
  stage1a_room2_script_active_map_base = BIOS_VDP_DEFAULT_PLANEA;
  stage1a_room2_script_pending_map_index = 0xFF;
}

static void stage1a_commit_room2_script_map(void)
{
  u8 pending_map_index = stage1a_room2_script_pending_map_index;
  if (pending_map_index == 0xFF ||
      pending_map_index != stage1a_room2_script_map_index + 1 ||
      stage1a_room2_script_tick + 1 <
        stage1a_room2_native_updates[pending_map_index])
    return;

  /* Run immediately after VBlank wait, before visible lines are scanned. */
  stage1a_set_plane_b_base(stage1a_room2_script_pending_map_base);
  stage1a_set_plane_a_base(stage1a_room2_script_pending_map_base);
  stage1a_room2_script_active_map_base =
    stage1a_room2_script_pending_map_base;
  stage1a_room2_script_map_index = pending_map_index;
  stage1a_room2_script_pending_map_index = 0xFF;
  if (pending_map_index == STAGE1A_ROOM2_NATIVE_PALETTE_SWITCH_MAP)
    stage1a_write_room2_native_hud(1);
}

static void stage1a_update_room2_script(void)
{
  if (stage1a_room2_script_tick < STAGE1A_ROOM2_SCRIPT_DURATION)
    ++stage1a_room2_script_tick;
  u8 next_map_index = stage1a_room2_script_map_index + 1;
  if (next_map_index < STAGE1A_ROOM2_NATIVE_MAP_COUNT) {
    u16 next_map_update =
      stage1a_room2_native_updates[next_map_index];
    if (stage1a_room2_script_pending_map_index == 0xFF &&
        stage1a_room2_script_tick + 1 >= next_map_update) {
      u16 inactive_map_base = stage1a_room2_script_active_map_base ==
        BIOS_VDP_DEFAULT_PLANEA ? BIOS_VDP_DEFAULT_PLANEB :
                                  BIOS_VDP_DEFAULT_PLANEA;
      /* Keep both planes on the current map while the next map is uploaded. */
      stage1a_set_plane_b_base(stage1a_room2_script_active_map_base);
      /* The inactive plane still contains the preceding inactive map. */
      u8 inactive_index = stage1a_room2_script_map_index ?
        stage1a_room2_script_map_index - 1 : 0;
      stage1a_write_room2_script_map(next_map_index, inactive_map_base,
                                     inactive_index);
      stage1a_room2_script_pending_map_index = next_map_index;
      stage1a_room2_script_pending_map_base = inactive_map_base;
      if (next_map_index == STAGE1A_ROOM2_NATIVE_PALETTE_SWITCH_MAP ||
          next_map_index == STAGE1A_ROOM2_NATIVE_PALETTE_REFRESH_MAP)
        bios_load_pal_update((Palette *)res_stage1a_room2_native_pal_late);
    }
  }
}

static void stage1a_draw_room2_script_sprites(u8 *next_slot)
{
  for (u8 i = 0; i < STAGE1A_ROOM2_NATIVE_INTRO_COUNT; ++i) {
    const Stage1ARoom2NativeIntroSprite *frame =
      &stage1a_room2_native_intro[i];
    if (frame->update != stage1a_room2_script_tick) continue;
    if (*next_slot >= 80) return;
    u8 slot = *next_slot;
    if (slot) bios_sprlist[slot - 1].next = slot;
    bios_sprlist[slot].pos_x = 128 + frame->x;
    bios_sprlist[slot].pos_y = 128 + frame->y;
    bios_sprlist[slot].width = frame->width / 8 - 1;
    bios_sprlist[slot].height = frame->height / 8 - 1;
    bios_sprlist[slot].tile = STAGE1A_ROOM2_NATIVE_INTRO_TILE_BASE +
                              frame->tile_offset;
    bios_sprlist[slot].palette = 3;
    bios_sprlist[slot].priority = 1;
    bios_sprlist[slot].h_flip = 0;
    bios_sprlist[slot].v_flip = 0;
    bios_sprlist[slot].next = slot + 1;
    ++*next_slot;
  }
}

static u16 stage1a_floor_y(u8 room, u16 x)
{
  if (room == 0) return 208;
  if (room == 3) {
    u16 top = res_roof_floor[(x & 2047) >> 3];
    return top ? top : 0xFFFF;
  }
  if (room == 1 && (x <= 132 || x >= 256)) return 208;
  return 0xFFFF;
}

static s16 stage1a_vertical_delta(s8 velocity)
{
  if (velocity < 0) return -(s16)((-velocity + 1) >> 1);
  return (s16)(velocity >> 1);
}

static void stage1a_source_step(u8 room, u16 *x, u16 *y,
                               u8 *x_fraction, s8 *x_speed, s8 *y_speed,
                               u8 *grounded, u8 *jump_hold_updates,
                               u16 pad, u8 jump_hit, u8 *flip)
{
  static const u16 pce_dx_q8[6] = {
    0x0010, 0x0020, 0x0040, 0x0080, 0x0100, 0x0180
  };
  u16 previous_x = *x;
  /* Respond on the first update and stop on release. Preserve the
   * recorded acceleration for the scripted ledge in area 2. */
  if (room != 1) {
    u16 direction = pad & (PAD_LEFT | PAD_RIGHT);
    if (direction == PAD_LEFT || direction == PAD_RIGHT) {
      *flip = direction == PAD_LEFT;
      *x_speed = *flip ? -20 : 20;
    } else {
      *x_speed = 0;
    }
  } else if ((pad & PAD_RIGHT) && !(pad & PAD_LEFT)) {
    *flip = 0;
    if (*x_speed < -4) *x_speed = 20;
    else if (*x_speed < 20) *x_speed += 4;
    if (*x_speed > 20) *x_speed = 20;
  } else if ((pad & PAD_LEFT) && !(pad & PAD_RIGHT)) {
    *flip = 1;
    if (*x_speed >= 4) *x_speed = -20;
    else if (*x_speed > -20) *x_speed -= 4;
    if (*x_speed < -20) *x_speed = -20;
  } else if (*x_speed > 0) {
    --*x_speed;
  } else if (*x_speed < 0) {
    ++*x_speed;
  }

  if (*x_speed) {
    u8 magnitude = *x_speed < 0 ? (u8)(-*x_speed) : (u8)*x_speed;
    u8 bucket = magnitude >> 2;
    if (bucket > 5) bucket = 5;
    u16 delta = pce_dx_q8[bucket];
    if (*x_speed > 0) {
      u16 sum = (u16)*x_fraction + delta;
      *x += sum >> 8;
      *x_fraction = (u8)sum;
    } else {
      if (*x_fraction >= delta) {
        *x_fraction -= delta;
      } else {
        u16 needed = delta - *x_fraction;
        u16 pixels = (needed + 255) >> 8;
        *x = *x > pixels ? *x - pixels : 0;
        *x_fraction = (u8)(pixels * 256 - needed);
      }
    }
  }

  /* Source collision clamps X at the drop wall after the player falls below
   * its ledge; the held input keeps speed but cannot move the actor through. */
  if (room == 1 && *y >= STAGE1A_ROOM1_WALL_Y &&
      *x > STAGE1A_ROOM1_WALL_X) {
    *x = STAGE1A_ROOM1_WALL_X;
    *x_fraction = 0;
  }
  if (room == 3) {
    u16 limit = STAGE1A_ROOM3_WALL_X;
    if (roof_arena && *x < 1808) *x = 1808;
    /* The player has an eight-pixel half width. Step up by jumping.
     * The two elevated signs leave clearance for a ground slide. */
    if (*x > previous_x) {
      if (previous_x <= 1528 && *x > 1528) limit = 1528;
      if (previous_x <= 1656 && *x > 1656) limit = 1656;
    } else if (*x < previous_x) {
      if (previous_x >= 1592 && *x < 1592) *x = 1592;
      if (previous_x >= 1720 && *x < 1720) *x = 1720;
    }
    if (*x > limit) *x = limit;
    if (*x != previous_x) {
      u16 edge = *x > previous_x ? *x + 7 : (*x >= 8 ? *x - 8 : 0);
      u16 support = stage1a_floor_y(3, edge);
      if (*y > support && stage1a_floor_y(3, previous_x) != support)
        *x = previous_x;
    }
    if (previous_x == *x) *x_fraction = 0;
  }

  /* Area 2 samples support at the position entering the source update. */
  u16 floor = stage1a_floor_y(room, room == 1 ? previous_x : *x);
  if (*grounded && (floor == 0xFFFF || *y < floor)) *grounded = 0;
  u8 jumping_now = 0;
  if (jump_hit && *grounded) {
    *y_speed = -5;
    *grounded = 0;
    *jump_hold_updates = 0;
    jumping_now = 1;
  }

  if (!*grounded) {
    if (room == 1 && floor != 0xFFFF && *y >= floor && *y_speed > 0) {
      *y = floor;
      *y_speed = 0;
      *grounded = 1;
      *jump_hold_updates = 0;
      return;
    }
    if (jumping_now) {
      *jump_hold_updates = 1;
    } else if (*y_speed < 0) {
      if ((pad & PAD_B) && *jump_hold_updates < STAGE1A_PCE_JUMP_HOLD_MAX) {
        ++*jump_hold_updates;
      } else {
        ++*y_speed;
        if (*y_speed == 0) *y_speed = 1;
      }
    } else if (*y_speed < (room == 1 ? 127 : 10)) {
      ++*y_speed;
    }

    /* The stored fall speed continues past 10, while movement caps at 5 px. */
    s16 dy = stage1a_vertical_delta(*y_speed > 10 ? 10 : *y_speed);
    if (dy < 0) {
      u16 rise = (u16)-dy;
      *y = *y > rise ? *y - rise : 0;
    } else if (dy > 0) {
      floor = stage1a_floor_y(room, *x);
      if (room != 1 && floor != 0xFFFF && *y <= floor && *y + dy >= floor) {
        *y = floor;
        *y_speed = 0;
        *grounded = 1;
        *jump_hold_updates = 0;
      } else {
        *y += dy;
      }
    } else if (floor != 0xFFFF && *y >= floor) {
      *y = floor;
      *y_speed = 0;
      *grounded = 1;
      *jump_hold_updates = 0;
    }
  } else {
    *y_speed = 0;
  }
}

static void stage1a_upload_word_ram_tiles(u16 tile_base, const u8 *tiles, u16 tile_count)
{
  u16 dest = vram_addr_from_tileidx(tile_base);
  u16 words = tile_count * 16;
  /* The VDP source counter wraps within its 128 KiB bank. */
  u32 bank_words = (0x20000UL - ((u32)tiles & 0x1FFFFUL)) >> 1;
  if (words > bank_words) {
    bios_dma_xfer_word_ram(to_vdp_addr(dest), tiles, (u16)bank_words);
    u16 bytes = (u16)(bank_words * 2);
    dest += bytes;
    tiles += bytes;
    words -= (u16)bank_words;
  }
  bios_dma_xfer_word_ram(to_vdp_addr(dest), tiles, words);
}

static void stage1a_hide_sprites(void)
{
  bios_sprlist[0].pos_y = 0;
  bios_sprlist[0].next = 0;
}

static void stage1a_upload_base_tiles(void)
{
  stage1a_upload_word_ram_tiles(0, res_stage1a_state_tiles,
                                 STAGE1A_STATE_TILE_COUNT);
  stage1a_upload_word_ram_tiles(STAGE1A_STATE_TILE_COUNT, res_window_player,
                                 4 * 48 + 1);
}

static void stage1a_load_room(u8 room, u16 blank)
{
  if (room == 1) {
    stage1a_room1_event_tick = 0;
    stage1a_room1_event_triggered = 0;
    stage1a_events[STAGE1A_TYPE17_EVENT] = stage1a_room1_initial_events[0];
    stage1a_events[STAGE1A_TRANSFORM_EVENT] = stage1a_room1_initial_events[1];
  }
  if (room == 2) {
    stage1a_room2_late_type22_loaded = 0;
    stage1a_room2_late_type19_frame = 0xFF;
    stage1a_room2_late_type20_frame = 0xFF;
    stage1a_room2_early_type19_frame = 0xFF;
    stage1a_room2_early_type20_frame = 0xFF;
  }
  bios_vdp_disp_disable();
  /* The meeting and fall are composed for a 256-pixel screen. */
  vdp_ctrl_16=VDP_REG_MODE4|((room==1 || room==2)?0:VDP_MASK_WIDTH_40CELL);
  vdp_ctrl_16 = VDP_REG_WIN_VPOS;
  vdp_ctrl_16 = VDP_REG_WIN_HPOS;
  vdp_ctrl_16 = VDP_REG_PL_SIZE | VDP_PL_W64 |
                (room == 2 ? STAGE1A_VDP_PL_H64 : VDP_PL_H32);
  if (room == 3 && stage1a_room2_script_tick == STAGE1A_ROOM2_SCRIPT_DURATION)
    stage1a_upload_base_tiles(); /* Area 3 temporarily reuses base patterns. */
  if (room == 1) {
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM1_HUD_BASE,
      res_stage1a_room1_hud + STAGE1A_STATE_HUD_COLS * STAGE1A_STATE_HUD_ROWS * 2,
      STAGE1A_ROOM1_HUD_COUNT);
    stage1a_upload_word_ram_tiles(STAGE1A_EVENT_TILE_BASE, res_stage1a_room1_event_tiles,
                                 STAGE1A_ROOM1_EVENT_TILE_COUNT);
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM1_WALK_TILE_BASE, res_stage1a_room1_walk_tiles,
                                 STAGE1A_ROOM1_WALK_TILE_COUNT);
  }
  if (room == 0 || room == 3)
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM3_WALK_TILE_BASE, room == 3 ? res_roof_walk : res_stage1a_room1_walk_tiles,
                                 STAGE1A_ROOM1_WALK_TILE_COUNT);
  if (room == 2 && STAGE1A_ROOM2_NATIVE_TILE_COUNT)
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM2_NATIVE_TILE_BASE,
      res_stage1a_room2_native_tiles, STAGE1A_ROOM2_NATIVE_TILE_COUNT);
  if (room == 2 && STAGE1A_ROOM2_NATIVE_INTRO_TILE_COUNT)
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM2_NATIVE_INTRO_TILE_BASE,
      res_stage1a_room2_native_intro, STAGE1A_ROOM2_NATIVE_INTRO_TILE_COUNT);
  if (room == 2) {
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM2_NATIVE_HUD_TILE_BASE,
      res_stage1a_room2_native_hud_tiles, STAGE1A_ROOM2_NATIVE_HUD_FIRST_COUNT);
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM2_NATIVE_HUD_SECOND_BASE,
      res_stage1a_room2_native_hud_tiles + STAGE1A_ROOM2_NATIVE_HUD_FIRST_COUNT * 32,
      STAGE1A_ROOM2_NATIVE_HUD_TILE_COUNT - STAGE1A_ROOM2_NATIVE_HUD_FIRST_COUNT);
  }
  /* PCE II maps to source $22=$02; this action sequence is area 4 only. */
  if (room == 3 && STAGE1A_ACTION_TILE_COUNT)
    bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(
                             STAGE1A_ACTION_TILE_BASE)),
                           res_stage1a_action_sprites,
                           208 * 16 /* IDs 21..24 reuse walk tiles */);
  if (room == 3) stage1a_upload_word_ram_tiles(1280,res_roof_bursts,120);
  if (room==1) {
    /* Make the clock opaque over the captor's vertical exit. Palette
     * one uses index 5 for solid black, unlike transparent index 0. */
    vdp_ctrl_16=VDP_REG_AUTOINC|2;
    vdp_ctrl_32=to_vdp_addr(STAGE1A_CLOCK_BASE*32)|VRAM_W;
    for (u16 i=0;i<320;i+=2) {
      u16 pixels=*(const u16 *)(res_stage1a_clock_tiles+320+i);
      for (u8 shift=0;shift<16;shift+=4)
        if (!(pixels&(15u<<shift))) pixels|=5u<<shift;
      vdp_data_16=pixels;
    }
  } else if (room==2) stage1a_upload_word_ram_tiles(STAGE1A_CLOCK_BASE, res_stage1a_clock_tiles + room * 320, 10);
  else stage1a_upload_word_ram_tiles(STAGE1A_CLOCK_BASE,(const u8 *)hud_ink,19);
  if (room == 2)
    stage1a_upload_word_ram_tiles(STAGE1A_CLOCK_BASE + 10, res_stage1a_clock_tiles + 4 * 320, 10);
  stage1a_restore_default_plane_bases();
  bios_plane_fill(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA) | VRAM_W,
                  63, 31, blank);
  bios_plane_fill(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB) | VRAM_W,
                  63, 31, blank);
  if (room == 2) {
    stage1a_room2_script_tick = 0;
    stage1a_room2_script_map_index = 0;
    stage1a_room2_script_pending_map_index = 0xFF;
    stage1a_room2_script_active_map_base = BIOS_VDP_DEFAULT_PLANEA;
    stage1a_write_room2_script_map(0, BIOS_VDP_DEFAULT_PLANEA, 0xFF);
    stage1a_write_room2_script_map(0, BIOS_VDP_DEFAULT_PLANEB, 0xFF);
    stage1a_write_room2_native_hud(0);
    vdp_ctrl_16 = VDP_REG_WIN_ADDR | (STAGE1A_ROOM2_WINDOW_ADDR >> 10);
    vdp_ctrl_16 = VDP_REG_WIN_VPOS | 6;
    stage1a_load_room2_early_event_frame(22, 125);
    stage1a_load_room2_early_event_frame(19, 50);
    stage1a_load_room2_early_event_frame(20, 52);
    stage1a_load_room2_late_asset(19, 50);
    stage1a_load_room2_late_asset(19, 51);
    stage1a_load_room2_late_asset(20, 52);
    stage1a_room2_late_type19_frame = 50;
    stage1a_room2_late_type20_frame = 52;
  } else if (room == 0 && STAGE1A_ROOM0_STREAM_COLS) {
    stage1a_stream_base_column = 0;
    for (u16 column = 0; column < 64; ++column)
      stage1a_write_stream_column(res_stage1a_room0_stream_map,
        STAGE1A_ROOM0_STREAM_COLS, STAGE1A_ROOM0_STREAM_ROWS,
        column, blank);
  } else if (room == 3) {
    roof_reset();
    roof_pointer = roof_freeze = magic_fx = 0;
    stage1a_upload_word_ram_tiles(812, res_roof_poses, 24);
    stage1a_upload_word_ram_tiles(1253, res_roof_poses+24*32, 16);
    stage1a_upload_word_ram_tiles(1271, res_roof_poses+40*32, 8);
    stage1a_upload_word_ram_tiles(615,res_stage1a_room3_hud+320,25);
    stage1a_upload_word_ram_tiles(STAGE1A_ACTION_TILE_BASE+36,res_stage1a_room3_hud+1120,4);
    roof_meter_tiles();
    roof_spell_tiles();
    stage1a_upload_word_ram_tiles(0, res_roof_tiles, ROOF_FIRST);
    stage1a_upload_word_ram_tiles(644, res_roof_tiles + ROOF_FIRST * 32, ROOF_SECOND);
    stage1a_upload_word_ram_tiles(644, res_roof_motion, 144);
    stage1a_stream_base_column = 0;
    for (u16 column = 0; column < 64; ++column)
      stage1a_write_stream_column(res_roof_map, 256, 22, column, blank);
  } else {
    bios_load_map(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA) | VRAM_W,
                  STAGE1A_ROOM_COLS - 1, STAGE1A_ROOM_ROWS - 1,
                  room_maps[room]);
  }
  if (room != 2) {
    /* Plane A is opaque here. Keep TIME and its label above the scenery
     * and independent of horizontal scrolling. */
    bios_plane_fill(to_vdp_addr(STAGE1A_WINDOW_ADDR) | VRAM_W, 63, 1, blank);
    if (room==1) {
      const u16 *cells=(const u16 *)res_stage1a_room1_hud;
      bios_plane_fill(to_vdp_addr(STAGE1A_WINDOW_ADDR)|VRAM_W,63,0,cells[0]|0x8000);
      for (u8 row=0;row<STAGE1A_STATE_HUD_ROWS;++row) {
        vdp_ctrl_32=to_vdp_addr(STAGE1A_WINDOW_ADDR+(row+2)*64)|VRAM_W;
        for (u8 col=0;col<32;++col) vdp_data_16=cells[row*40+col]|0x8000;
      }
    } else {
      bios_load_map(to_vdp_addr(STAGE1A_WINDOW_ADDR + 2 * 128) | VRAM_W,
                    STAGE1A_STATE_HUD_COLS - 1, STAGE1A_STATE_HUD_ROWS - 1,
                    room_huds[room]);
    }
    stage1a_draw_clock(room, 0);
    vdp_ctrl_16 = VDP_REG_WIN_ADDR | (STAGE1A_WINDOW_ADDR >> 10);
    vdp_ctrl_16 = VDP_REG_WIN_VPOS | 6;
  }
  if (room == 2) stage1a_set_room2_native_scroll(0);
  else stage1a_set_vertical_scroll(-STAGE1A_FIELD_TOP);
  stage1a_set_scroll(0);
  if (room == 0) stage_items_upload();
  if (room == 3) {
    stage1a_type2 = (Stage1AFlyer){0};
    stage1a_wave = previous_wave = (Stage1AWave){0};
    /* Queue CRAM only after the tile and map writes have finished. */
    bios_load_pal_update((Palette *)res_roof_pal);
    /* The main loop reveals the room after the first SAT has been published. */
    return;
  }
  /* Queue the palette after the VRAM writes. Otherwise a VBlank during
   * the map transfer can redirect its last words into CRAM. */
  bios_load_pal_update((Palette *)(room == 2 ? res_stage1a_room2_script_intro_pal
                                               : room_palettes[room]));
  stage1a_hide_sprites();
  bios_copy_sprlist();
  bios_vblank_wait_default();
#ifdef VALIS3_PAL
  /* The PAL BIOS can return during the last visible lines of the V30
   * meeting. Keep them blank until the V counter reaches line 240. */
  if (room == 1)
    while (vdp_hvcounter_v < STAGE1A_ACTIVE_HEIGHT) {}
#endif
  bios_vdp_disp_enable();
}

static void stage1a_leave(void)
{
  /* The next module can reuse the VDP without resetting VSRAM. */
  bios_vdp_disp_disable();
  vdp_ctrl_16 = VDP_REG_WIN_VPOS;
  stage1a_restore_default_plane_bases();
  stage1a_set_vertical_scroll(0);
  stage1a_set_scroll(0);
}

#include "stage1a_dialogue.h"

/* Window rows below the HUD, using the unused tail of the action bank.
 * One tile per column. Keep the same palette as the rooftop actors. */
static void boss_caption(const char *line)
{
  u8 n=0;
  while (line[n]) ++n;
  u8 left=(40-n)/2;
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  for (u8 i=0;i<40;i++) {
    u8 c=i>=left && i<left+n ? line[i-left] : ' ';
    vdp_ctrl_32=to_vdp_addr((1205+i)*32)|VRAM_W;
    for (u8 y=0;y<8;y++) {
      u8 bits=caption_font[c-' '][y];
      u32 pixels=0;
      for (u8 x=0;x<8;x++) pixels=pixels<<4|((bits&(32>>x))?15:14);
      vdp_data_32=pixels;
    }
  }
  vdp_ctrl_32=to_vdp_addr(STAGE1A_WINDOW_ADDR+6*128)|VRAM_W;
  for (u8 i=0;i<40;i++) vdp_data_16=0xe000|(1205+i);
  vdp_ctrl_16=VDP_REG_WIN_VPOS|7;
}

#ifdef VALIS3_PAL
#define VOICE_FRAME(n) (((n)*5+3)/6)
#else
#define VOICE_FRAME(n) (n)
#endif


/* The roll is 32 pixels wide. Its visual centre can move separately
 * from the feet, but must stay on the same side of each solid edge. */
static u16 roll_center(u16 x,u16 feet,u16 camera,s16 dx)
{
  s16 left=roof_arena ? 1808 : camera+16;
  s16 right=camera+304;
  s16 center=(s16)x+dx;
  for (u16 sign=1536;sign<=1664;sign+=128) {
    if (x<sign && sign-16<right) right=sign-16;
    if (x>=sign+48 && sign+64>left) left=sign+64;
  }
  /* Use the actual edge of the first higher tile, even when the
   * requested offset would put the sprite two tiles into the ledge. */
  if (feet<=208) {
    for (s16 edge=x&~7;edge>left-16;edge-=8) {
      if (edge<=(s16)x-32) break;
      if (stage1a_floor_y(3,edge-1)<feet) { left=edge+16; break; }
    }
    for (s16 edge=(x&~7)+8;edge<right+16 && edge<=x+32;edge+=8)
      if (stage1a_floor_y(3,edge)<feet) { right=edge-16; break; }
  }
  if (center<left) center=left;
  if (center>right) center=right;
  return center;
}

void main(void)
{
  u8 room = 0, flip = 0, voice_done = 0;
  u8 hurt_flip=0;
  u16 x = 32, y = 208;
  u16 saved_x = 0, saved_y = 0;
  u16 blank = STAGE1A_STATE_TILE_COUNT + 4 * 48;
  u8 x_fraction = 0, grounded = 1, jump_hold_updates = 0;
  u8 source_phase = 0, action_tick = 0;
  u8 room1_walk_tick = 0, room1_air_pose = 0;
  u8 room3_walk_tick = 0;
  enum { ROOM3_DRAW_FIRST_SAT, ROOM3_WAIT_FOR_VBLANK, ROOM3_VISIBLE };
  u8 room3_reveal = ROOM3_DRAW_FIRST_SAT;
  u8 player_hp;
  u8 attack_air = 0, action_charge = 0, run_down_window = 0, low_attack = 0;
  s8 x_speed = 0, y_speed = 0;
  u16 camera_x = 0;

  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage1a_display_registers);
  bios_vdp_disp_disable();
  stage1a_upload_base_tiles();

  if (*ga_reg_comcmd4 == CITY_MEETING_MARKER) {
    *ga_reg_comcmd4 = 0;
    room = 1;
    x = stage1a_player_spawn_x[room];
    y = stage1a_player_spawn_y[room];
    grounded = 0;
  } else if (engine_resume_position(FILE_STAGE1A_MMD, &saved_x, &saved_y)) {
    if (saved_x & STAGE1A_SAVE_MARK) {
      room = (u8)((saved_x >> 11) & 3);
      x = saved_x & 0x07FF;
    } else {
      /* Accept checkpoints written by the previous 8-bit room encoding. */
      room = (u8)(saved_x >> 8);
      x = saved_x & 0x00FF;
    }
    if (room >= STAGE1A_ROOM_COUNT) room = 0;
    y = saved_y;
    u16 floor = stage1a_floor_y(room, x);
    grounded = floor != 0xFFFF && y >= floor;
    if (grounded) y = floor;
  }
  hero=YUKO;
  party_reset();
  hero_loaded=hero_pending=hero_portrait=255;
  hero_swap=0;
  story_skip=0;
  stage_items_begin(FILE_STAGE1A_MMD, &player_hp);
  /* Disc track 22 is PCE track 38. Keep it running across room changes. */
  engine_repeat_cdda(22);
  stage1a_load_room(room, blank);
  /* Entering from CITY (or a save) skips the end-of-loop draw normally
   * done on leaving room 0. Queue both actors before the first VBlank. */
  if (room == 1) {
    u8 end = 0;
    x=32; y=208;
    stage1a_draw_player_pieces(STAGE1A_ROOM1_WALK_TILE_BASE, x, y,
                              stage1a_room1_walk_ticks[0], flip, &end);
    stage1a_draw_event_sprites(room, &end);
    if (end) bios_sprlist[end - 1].next = 0;
    bios_copy_sprlist();
    story_dialogue(1);
  }
  if (room == 3) camera_x = stage1a_camera_for_room3(x, camera_x);

  for (;;)
  {
    bios_vblank_wait_default();
    if (room==1 && !story_skip) meeting_lights();
    if (room == 3) { party_vblank(); roof_hud(player_hp, action_charge); roof_reward_upload(); }
    if (room == 3 && room3_reveal == ROOM3_WAIT_FOR_VBLANK) {
      bios_vdp_disp_enable();
      room3_reveal = ROOM3_VISIBLE;
    }
    if (room == 2) {
      stage1a_commit_room2_script_map();
      stage1a_set_room2_native_scroll(stage1a_room2_script_tick);
      stage1a_set_room2_native_colors(stage1a_room2_script_tick);
      /* The BIOS just copied the SAT from the previous iteration. Upload
       * the tiles for that same script tick before advancing the actors. */
      stage1a_commit_room2_actor_tiles();
    } else if (room != 1 && (campaign_clock > clock_displayed * CLOCK_HZ ||
               campaign_clock + CLOCK_HZ <= clock_displayed * CLOCK_HZ)) {
      stage1a_draw_clock(room, 0);
    }
    u16 pad = bios_joy1_hold;
    /* A+C cycles the party on the rooftops. Keep Start for checkpoints. */
    u8 change=room==3 && (pad&(PAD_A|PAD_C))==(PAD_A|PAD_C);
    if (change && (bios_joy1_hit&(PAD_A|PAD_C)) && grounded &&
        !cast_frame && !action_tick && !run_down_window && !roof_clear && !hero_swap) {
      hero_swap=128;
      stage1a_wave.ticks=previous_wave.ticks=0;
      party_reset();
      room3_walk_tick=0;
    }
    if (hero_swap) {
      --hero_swap;
      if (hero_swap==64) {
        hero=hero==VALNA?YUKO:hero+1;
        hero_pending=hero? (hero-1)*32 : 255;
        u8 end=0;
        if (hero) party_draw(x-camera_x,y,flip,&end,0,1,0,0,0,0,0,0);
        else stage1a_draw_player_pieces(STAGE1A_ROOM3_WALK_TILE_BASE,
                                        x-camera_x,y,0,flip,&end);
        roof_draw_magic(camera_x,&end);
        stage1a_draw_type2(camera_x,&end);
        roof_draw(camera_x,x,&end);
        if (end) bios_sprlist[end-1].next=0;
      }
      /* Blink only the player's SAT entries during the transformation. */
      u16 saved[10];
      u8 count=hero ? party_pose(hero_pending)[0] : stage1a_room1_walk_frames[0].count;
      for (u8 i=0;i<count;i++) {
        saved[i]=bios_sprlist[i].pos_y;
        if (hero_swap&4) bios_sprlist[i].pos_y=0;
      }
      bios_copy_sprlist();
      for (u8 i=0;i<count;i++) bios_sprlist[i].pos_y=saved[i];
      continue;
    }
    u8 cast = room == 3 && !change && stage_spell_input();
    if (room == 3 && cast_frame) pad = 0;
    u8 weapon_edge = !change && !(room == 3 && cast_frame) && !cast && (bios_joy1_hit & (PAD_A | PAD_C));
    u8 run_down_combo = room == 3 &&
      (bios_joy1_hit & (PAD_START | PAD_B)) && (pad & PAD_DOWN) && grounded;
    u8 source_updates = 1;
#ifdef VALIS3_PAL
    source_phase += 6;
    source_updates = 0;
    while (source_phase >= 5) {
      source_phase -= 5;
      ++source_updates;
    }
#endif
    for (u8 update = 0; update < source_updates; ++update) {
      /* Source PCE II writes $02 to the new-press field tested at $487C. */
      u8 dash_this_update = 0;
      u16 before_dash = x;
      /* TIME pauses through the transformation and the scripted descent. */
      if ((room == 0 || room == 3) && campaign_clock) --campaign_clock;
      if (room == 3) {
        if (!run_down_window && action_charge < STG1A_ACTION_CHARGE_MAX)
          ++action_charge;
        if (run_down_window) {
          /* Keep the final low pose until the whole body clears the sign. */
          if (run_down_window == 1 && ((x > 1528 && x < 1592) ||
                                      (x > 1656 && x < 1720)))
            run_down_window = 2;
          if (run_down_window > 1) {
            --run_down_window;
            stage1a_run_down_step(&x, flip);
            dash_this_update = 1;
          } else {
            /* Source update 77 returns to normal movement and friction. */
            run_down_window = 0;
          }
        } else if (update == 0 && run_down_combo) {
          if (hero==CHAM) stage1a_wave.ticks = 0;
          if (pad & PAD_LEFT) flip = 1;
          else if (pad & PAD_RIGHT) flip = 0;
          run_down_window = STAGE1A_ACTION_RUNDOWN_FRAME_COUNT;
          action_charge = 0;
          action_tick = 0;
          x_speed = flip ? -24 : 24;
          x_fraction = 0;
          stage1a_run_down_step(&x, flip);
          dash_this_update = 1;
        } else if (action_tick) {
          /* The source pose sequence occupies updates 1-23 after PCE II. */
          if (action_tick < STAGE1A_ACTION_PCE2_FRAME_COUNT + (hero==CHAM && (low_attack || attack_air) ? 2 : 0))
            ++action_tick;
          else
            action_tick = 0;
        } else if (update == 0 && !run_down_combo && weapon_edge) {
          if (pad & PAD_LEFT) flip = 1;
          else if (pad & PAD_RIGHT) flip = 0;
          attack_air = !grounded;
          low_attack = grounded && (pad & PAD_DOWN);
          action_tick = 1;
          if (!hero && stage1a_wave.ticks) previous_wave=stage1a_wave;
          stage1a_wave_start(&stage1a_wave, x, y, flip,
                             action_charge == STG1A_ACTION_CHARGE_MAX,campaign_items.power);
          stage1a_wave.low = low_attack;
          party_charged=action_charge==STG1A_ACTION_CHARGE_MAX;
          action_charge = 0;
          if (hero) stage1a_wave.ticks=0;
          if (hero!=CHAM) engine_audio_command(CMD_PLAY_SFX,hero==VALNA?CITY_SFX_BOLT:CITY_SFX_SWORD);
        }
      }
      if (room==3 && hero==VALNA && action_tick==1)
        party_attack(action_tick,x,y,flip,low_attack,grounded);
      /* Sliding off an edge must return control to gravity. */
      if (dash_this_update) {
        if (roof_arena && x < 1808) x = 1808;
        u16 support = stage1a_floor_y(3, x);
        if (support != y) {
          if (support < y) x = before_dash;
          run_down_window = 0;
          dash_this_update = 0;
        }
      }
      u8 attack_flip = flip;
      if (room == 3 && grounded && (pad & PAD_DOWN) && !dash_this_update && !action_tick) {
        if (pad & PAD_LEFT) flip = 1;
        else if (pad & PAD_RIGHT) flip = 0;
        pad &= ~(PAD_LEFT | PAD_RIGHT);
      }
      /* PCE back30j 2396..2426: the first beetle's recoil replaces
       * horizontal walking until the 31st update, even with Right held. */
      u16 motion_pad = pad;
      if (room==3 && stage1a_type2.player_hit_timer > STG1A_PLAYER_HURT_TICKS-31)
        motion_pad &= ~(PAD_LEFT | PAD_RIGHT);
      if (!(room == 3 && cast_frame && grounded) && (room == 0 || room == 3) && (!action_tick || !grounded) && !dash_this_update)
        stage1a_source_step(room, &x, &y, &x_fraction, &x_speed, &y_speed,
                           &grounded, &jump_hold_updates, motion_pad,
                           update == 0 && !run_down_combo && (bios_joy1_hit & PAD_B), &flip);
      if (room == 3 && action_tick) flip = attack_flip;
      if (room == 0) {
        if (!grounded || !x_speed || !x) room1_walk_tick = 0;
        else if (++room1_walk_tick > STAGE1A_ROOM1_WALK_TICKS) room1_walk_tick = 1;
      }
      if (room == 3) {
        if (!grounded || !x_speed)
          room3_walk_tick = 0;
        else if (!action_tick && !dash_this_update) {
          if (!room3_walk_tick)
            room3_walk_tick = hero ? 1 : STAGE1A_ROOM3_WALK_FIRST_TICK;
          else if (++room3_walk_tick > STAGE1A_ROOM1_WALK_TICKS)
            room3_walk_tick = 1;
        }
        u16 beetle_camera=stage1a_camera_for_room3(x,camera_x);
        if (!roof_arena) {
          if (ice_ticks[ROOF_COUNT+1]) {
            --ice_ticks[ROOF_COUNT+1];
            if (stage1a_type2.hit_timer) --stage1a_type2.hit_timer;
            if (stage1a_type2.player_hit_timer) --stage1a_type2.player_hit_timer;
          } else if (!roof_freeze) stage1a_flyer_step(&stage1a_type2, &x, beetle_camera, motion_pad);
        }
        else {
          stage1a_type2.active = 0;
          stage1a_type2.player_hit_timer = 0;
        }
        u8 crouch = grounded && (action_tick ? low_attack : (pad & PAD_DOWN));
        u8 old_hp=player_hp, flyer_hp=stage1a_type2.hp;
        u8 impact = roof_invul && !dash_this_update ? 0 : stage1a_flyer_contact(&stage1a_type2, x, y,
                                         crouch,
                                         dash_this_update, flip, &player_hp);
        if (player_hp<old_hp) roof_invul=STG1A_PLAYER_HURT_TICKS+1;
        if (hero==CHAM && action_tick) party_attack(action_tick,x,y,flip,low_attack,!attack_air);
        impact |= hero ? party_step(&stage1a_type2) : stage1a_wave_step(&stage1a_wave,&stage1a_type2,beetle_camera);
        if (!hero) impact |= stage1a_wave_step(&previous_wave,&stage1a_type2,beetle_camera);
        u8 contact = 0;
        if (!roof_freeze || roof_clear)
          contact = roof_step(x, y, dash_this_update, crouch, &player_hp, beetle_camera);
        impact |= contact;
        u8 hurt=player_hp<old_hp;
        if (hurt) hurt_flip=flip;
        roof_stars_step(camera_x,x,y,&player_hp);
        roof_magic_step(x,y,camera_x,flip,cast && !update && !dash_this_update && !action_tick);
        u8 killed=roof_deaths(flyer_hp);
        if (hurt || killed || impact)
          engine_audio_command(CMD_PLAY_SFX, contact==2 ? CITY_SFX_ORB : hurt ? CITY_SFX_HURT :
                               killed ? CITY_SFX_DEFEAT : CITY_SFX_HIT);
        if (y > 272) player_hp = 0;
        if (!player_hp) {
          campaign_items.hp = player_hp;
          campaign_lose_life();
          player_hp = campaign_items.hp;
          if (stage_items_game_over()) {
            stage1a_leave();
            return;
          }
          x = roof_arena ? 1833 : stage1a_player_spawn_x[room];
          y = stage1a_player_spawn_y[room];
          camera_x = roof_arena ? STAGE1A_ROOM3_CAMERA_MAX : 0;
          if (!roof_arena) roof_reset();
          for (u8 i=0;i<ROOF_COUNT+2;i++) ice_ticks[i]=0;
          cast_frame = fire_age = magic_fx = roof_freeze = 0;
          /* A new life resets both the contents and the open-star mask. */
          roof_open = roof_pointer = 0;
          party_reset();
          campaign_items.collected[FILE_STAGE1A_MMD] &= 7;
          roof_invul = 90;
          roof_hurt = 0;
          flip = action_tick = action_charge = run_down_window = 0;
          x_fraction = jump_hold_updates = 0;
          x_speed = y_speed = 0;
          room3_walk_tick = 0;
          grounded = 1;
          stage1a_type2 = (Stage1AFlyer){0};
          stage1a_wave = previous_wave = (Stage1AWave){0};
        }

      }
      stage1a_update_event_objects(room);
      if (room==1) {
        u16 t=stage1a_room1_event_tick;
        meeting_pose(t,&x,&y,&room1_walk_tick,&room1_air_pose);
        /* Do not step past a page on a double-update PAL frame. */
        if (t==87 || t==188 || t==216 || t==282) break;
      }
      if (room == 2) stage1a_update_room2_script();
      if (room==2 && stage1a_room2_script_tick==705) break;
    }

    if (room == 2 && stage1a_room2_script_tick >=
                     STAGE1A_ROOM2_SCRIPT_DURATION) {
      if (!story_skip) story_fade(32);
      room = 3;
      x = stage1a_player_spawn_x[room];
      y = stage1a_player_spawn_y[room];
      camera_x = 0;
      x_fraction = jump_hold_updates = 0;
      x_speed = y_speed = 0;
      grounded = 1;
      flip = 0;
      action_tick = 0;
      action_charge = run_down_window = 0;
      stage1a_load_room(room, blank);
    } else if ((room == 0 && x >= STAGE1A_ROOM0_EXIT_X) ||
        (room == 1 && y >= (story_skip?280:STAGE1A_ROOM1_EXIT_Y))) {
      if (room==1 && !story_skip) story_fade(52);
      ++room;
      room1_walk_tick = room1_air_pose = 0;
      x = stage1a_player_spawn_x[room];
      y = stage1a_player_spawn_y[room];
      x_fraction = jump_hold_updates = 0;
      x_speed = y_speed = 0;
      grounded = room >= 2;
      flip = 0;
      action_tick = 0;
      stage1a_load_room(room, blank);
    }

    if (room == 3 && roof_clear) {
      roof_rescue(x,y);
      bios_vblank_wait_default(); /* Let the preceding SAT finish its frame. */
      stage1a_leave();
      engine_transition_scene(FILE_STAGE2_MMD, FILE_STORY_LAST, 32, 160,
                              &next_module);
      return;
    }

    u16 camera = 0;
    if (room == 0) {
      camera_x = stage1a_camera_for_room0(x);
      camera = camera_x;
      stage1a_update_stream(camera, blank, res_stage1a_room0_stream_map,
                            STAGE1A_ROOM0_STREAM_COLS, STAGE1A_ROOM0_STREAM_ROWS);
      stage1a_set_scroll(camera);
    } else if (room == 3) {
      camera_x = roof_arena ? STAGE1A_ROOM3_CAMERA_MAX : stage1a_camera_for_room3(x, camera_x);
      camera = camera_x;
      stage1a_update_stream(camera, blank, res_roof_map, 256, 22);
      stage1a_set_scroll(camera);
    }

    if (room == 2) {
      u8 sprite_end = 0;
      stage1a_draw_room2_script_sprites(&sprite_end);
      stage1a_draw_event_sprites(room, &sprite_end);
      if (sprite_end) bios_sprlist[sprite_end - 1].next = 0;
      else stage1a_hide_sprites();
    } else {
      u8 items_active = room == 0 || room == 3;
      stage_items_tick(room, x, y, &player_hp, items_active, !flip, weapon_edge);
      u8 sprite_end = 0;
      u8 hurt_age = STG1A_PLAYER_HURT_TICKS -
                    stage1a_type2.player_hit_timer;
      if (room == 3 && roof_hurt && !action_tick && !run_down_window)
        hurt_age = STAGE1A_ACTION_HURT_FRAME_COUNT + 1 - roof_hurt;
      u8 hurt_animation = room == 3 && !action_tick && !run_down_window && hurt_age &&
                          hurt_age <= STAGE1A_ACTION_HURT_FRAME_COUNT;
      if (room == 1) {
        u8 room_pose = room1_air_pose ? room1_air_pose : stage1a_room1_walk_ticks[room1_walk_tick];
        stage1a_draw_player_pieces(STAGE1A_ROOM1_WALK_TILE_BASE, x, y,
                                  room_pose, flip, &sprite_end);
      } else if (room==3 && hero) {
        party_draw(x-camera,y,flip,&sprite_end,room3_walk_tick,grounded,y_speed,
                   action_tick?low_attack:!!(pad&PAD_DOWN),action_tick,run_down_window,
                   hurt_animation,cast_frame);
      } else if (room == 3 && cast_frame) {
        roof_cast_pose(x-camera,y,flip,&sprite_end);
      } else if (hurt_animation) {
        /* The first beetle already moves the world anchor. Other hits
         * roll within the body width while keeping the feet on the same
         * collision path. Ease back into the two standing recovery poses. */
        /* Keep the feet anchored through all 46 frames. Ease one pixel
         * per update instead of jumping several pixels every four. */
        s16 dx=0;
        if (roof_hurt) {
          dx=hurt_age<=14 ? hurt_age : hurt_age<=32 ? 14 : 46-hurt_age;
        }
        stage1a_draw_action_sprites(
          STAGE1A_ACTION_HURT_FRAME_FIRST + hurt_age - 1,
          roll_center(x,y,camera,hurt_flip?dx:-dx), y, camera,
          hurt_flip, &sprite_end);
      } else if (room == 3 && run_down_window) {
        u8 frame = STAGE1A_ACTION_RUNDOWN_FRAME_FIRST +
          STAGE1A_ACTION_RUNDOWN_FRAME_COUNT - run_down_window;
        stage1a_draw_action_sprites(frame, x, y, camera, flip,
                                    &sprite_end);
      } else if (room == 3 && action_tick && (!grounded || low_attack)) {
        u8 pose = !grounded ? (action_tick<=6?0:action_tick<=9?1:action_tick<=13?2:3) :
                  action_tick <= 4 ? 0 : action_tick <= 8 ? 1 : action_tick <= 12 ? 2 : 3;
        roof_draw_pose(pose + (grounded ? 0 : 4), x-camera, y, flip, &sprite_end);
      } else if (room == 3 && !action_tick && grounded && (pad & PAD_DOWN)) {
        roof_draw_pose(0, x-camera, y, flip, &sprite_end);
      } else if (action_tick) {
        stage1a_draw_action_sprites(action_tick - 1, x, y, camera, flip,
                                    &sprite_end);
      } else {
        u8 tick = room == 3 ? room3_walk_tick : room1_walk_tick;
        u8 pose = grounded ? stage1a_room1_walk_ticks[tick] :
          (y_speed < 0 ? STAGE1A_ROOM1_JUMP_FRAME : STAGE1A_ROOM1_FALL_FRAME);
        stage1a_draw_player_pieces(STAGE1A_ROOM3_WALK_TILE_BASE,
                                  (s16)x - (s16)camera, y, pose, flip, &sprite_end);
      }
      if (room == 3) {
        if (!hurt_animation && !action_tick && !run_down_window && ((stage1a_type2.player_hit_timer | roof_invul) & 4))
          for (u8 i = 0; i < sprite_end; ++i) bios_sprlist[i].pos_y = 0;
        if (hero==YUKO) {
          stage1a_draw_wave(&stage1a_wave,camera,&sprite_end);
          stage1a_draw_wave(&previous_wave,camera,&sprite_end);
        }
        else if (hero==VALNA) {
          for (u8 i=0;i<6;i++) party_bolt(bolts+i,camera,&sprite_end);
        }
        roof_draw_magic(camera, &sprite_end);
        u8 first=sprite_end;
        stage1a_draw_type2(camera, &sprite_end);
        roof_ice_palette(first,sprite_end,ice_ticks[ROOF_COUNT+1]);
        roof_draw(camera, x, &sprite_end);
      }
      stage1a_draw_event_sprites(room, &sprite_end);
      if (sprite_end) bios_sprlist[sprite_end - 1].next = 0;
      if (sprite_end && items_active) stage_items_draw(sprite_end - 1, room, camera, 0, 320);
    }
    bios_copy_sprlist();
    if ((room==1 || room==2) && !story_skip) {
      story_dialogue(room);
      if (story_skip) continue;
    }
    if (room==3 && roof_arena && roof_boss.age>=13 && roof_upload==9 && !voice_done) {
      voice_done=1;
      if (!(bios_joy1_hold&PAD_UP)) {
        engine_audio_command(CMD_PLAY_ONCE,23);
        /* Original track 39 lasts 17.04 seconds. */
        for (u16 t=0;t<VOICE_FRAME(1022);t++) {
          bios_vblank_wait_default();
          if (bios_joy1_hit&PAD_START) break;
          switch (t) {
            case VOICE_FRAME(192): boss_caption("DEMON: Quite a flashy greeting."); break;
            case VOICE_FRAME(381): boss_caption("Did you like it, Warrior of Valis?"); break;
            case VOICE_FRAME(615): boss_caption("YUKO: Why did you do that?!"); break;
            case VOICE_FRAME(726): boss_caption("DEMON: Ask your own sword!"); break;
            case VOICE_FRAME(885): vdp_ctrl_16=VDP_REG_WIN_VPOS|6; break;
          }
        }
        vdp_ctrl_16=VDP_REG_WIN_VPOS|6;
        engine_repeat_cdda(27);
      } else engine_repeat_cdda(27);
      continue;
    }
    if (room == 3 && room3_reveal == ROOM3_DRAW_FIRST_SAT)
      room3_reveal = ROOM3_WAIT_FOR_VBLANK;
    if ((bios_joy1_hit & PAD_START) && (room==1 || room==2)) {
      story_skip=1;
    } else if ((bios_joy1_hit & PAD_START) && !run_down_combo) {
      stage1a_leave();
      engine_save_position(FILE_STAGE1A_MMD,
                           STAGE1A_SAVE_MARK | ((u16)room << 11) |
                             (x & 0x07FF), y);
      next_module = FILE_GAME_MMD;
      return;
    }
  }
}
