/* STG1A runtime maps and measured PCE player motion for areas 1, 2 and 4. */
#include "captured_window.h"
#include "stage1a_state_assets.h"
#include "stage1a_event_assets.h"
#include "stage1a_room1_walk.h"
#include "stage1a_room2_actor_replay.h"
#include "stage1a_room2_late_event_assets.h"
#include "stage1a_action_assets.h"
#include "stage1a_native_postures.h"
#include "stage1a_room2_script_assets.h"
#include "stage1a_room2_script_sprites.h"
#include "stage1a_type2_assets.h"
#include "stage1a_combat.h"

extern u8 next_module;
extern u8 res_stage1a_state_tiles[], res_window_player[];
extern u8 res_stage1a_room2_script_maps[], res_stage1a_room2_script_tiles[];
extern u8 res_stage1a_room2_script_sprites[], res_stage1a_room2_script_pal[];
extern u8 res_stage1a_room2_script_intro_pal[];
extern u8 res_stage1a_room2_script_pal_late[];
extern u8 res_stage1a_room1_event_tiles[];
extern const u8 res_stage1a_room1_walk_tiles[];
extern const u8 res_stage1a_room3_walk_tiles[];
extern const u8 res_stage1a_room1_type18_pal[];
extern u8 res_stage1a_room2_event_tiles[];
extern u8 res_stage1a_room2_late_event_tiles[];
extern u8 res_stage1a_action_sprites[];
extern const u8 res_stage1a_native_postures[];
extern u8 res_stage1a_type2_sprites[];
extern u8 res_stage1a_room0_stream_map[], res_stage1a_room3_stream_map[];
extern u8 res_stage1a_room0_pal[], res_stage1a_room1_pal[];
extern u8 res_stage1a_room2_pal[], res_stage1a_room3_pal[];
extern u8 res_stage1a_room3_type2_pal[];
extern u8 res_stage1a_room0_map[], res_stage1a_room1_map[];
extern u8 res_stage1a_room2_map[], res_stage1a_room3_map[];
extern u8 res_stage1a_room0_hud[], res_stage1a_room1_hud[];
extern u8 res_stage1a_room2_hud[], res_stage1a_room3_hud[];

u32 stage1a_saved_stack_pointer;

static u8 *room_palettes[STAGE1A_ROOM_COUNT] = {
  res_stage1a_room0_pal, res_stage1a_room1_pal,
  res_stage1a_room2_pal, res_stage1a_room3_pal
};
static u8 *room_maps[STAGE1A_ROOM_COUNT] = {
  res_stage1a_room0_map, res_stage1a_room1_map,
  res_stage1a_room2_map, res_stage1a_room3_map
};
static u8 *room_huds[STAGE1A_ROOM_COUNT] = {
  res_stage1a_room0_hud, res_stage1a_room1_hud,
  res_stage1a_room2_hud, res_stage1a_room3_hud
};
#define STAGE1A_H40_SAT_ADDR 0xB800
#define STAGE1A_HSCROLL_ADDR 0xBC00
#define STAGE1A_ROOM1_WALK_TILE_BASE (STAGE1A_EVENT_TILE_BASE + STAGE1A_ROOM1_EVENT_TILE_COUNT)
#define STAGE1A_ROOM3_WALK_TILE_BASE STAGE1A_EVENT_TILE_BASE

/* Area 2's contiguous event bank must fit between the base patterns and
 * the first VDP table in the H40 layout. The end address is exclusive. */
#if STAGE1A_EVENT_TILE_BASE < STAGE1A_STATE_TILE_COUNT + 4 * 48 + 1
#error "STG1A area 2 event tiles overlap the base patterns"
#endif
#if (STAGE1A_ROOM1_WALK_TILE_BASE + STAGE1A_ROOM1_WALK_TILE_COUNT) * 32 > STAGE1A_H40_SAT_ADDR
#error "STG1A area 2 sprite tiles overlap the VDP tables"
#endif
#if STAGE1A_ROOM3_WALK_TILE_BASE + STAGE1A_ROOM1_WALK_TILE_COUNT > STAGE1A_ACTION_TILE_BASE
#error "STG1A area 4 player tiles overlap the action bank"
#endif
_Static_assert(STAGE1A_ACTION_TILE_BASE + STAGE1A_ACTION_TILE_COUNT <= STG1A_ITEM_TILE,
               "STG1A action tiles overlap the item bank");
_Static_assert(STAGE1A_POSTURE_TILE_BASE >= STAGE1A_STATE_TILE_COUNT &&
               STAGE1A_POSTURE_TILE_BASE + STAGE1A_POSTURE_TILE_COUNT <=
                 STAGE1A_STATE_TILE_COUNT + 4 * 48,
               "STG1A native postures overlap terrain or the preserved blank tile");
_Static_assert(STG1A_ITEM_TILE + ITEM_TILE_COUNT <= STAGE1A_TYPE2_TILE_BASE,
               "STG1A item tiles overlap Type 2");
_Static_assert((STAGE1A_TYPE2_TILE_BASE + STAGE1A_TYPE2_TILE_COUNT) * 32 <= STAGE1A_H40_SAT_ADDR,
               "STG1A Type 2 tiles overlap the VDP tables");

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
#define STAGE1A_ROOM1_TYPE18_HIDE_UPDATE 283
#define STAGE1A_ROOM1_TYPE18_STOP_UPDATE 334
#define STAGE1A_ROOM0_CAMERA_MAX 512
#define STAGE1A_ROOM3_WALL_X 248
#define STAGE1A_ROOM3_LEFT_X 16
#define STAGE1A_ROOM3_CAMERA_LEFT 112
#define STAGE1A_ROOM3_CAMERA_RIGHT 143
#define STAGE1A_ROOM3_CAMERA_MAX 105
#define STAGE1A_ROOM3_EXIT_START_X 242
#define STAGE1A_ROOM3_EXIT_DELAY 95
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
static Stage1AWave stage1a_wave;
/* Retail $5161 checks the free-running $22D0 bit 1 while hurt, including
 * the 46-frame pose sequence. It does not blink from the hurt countdown. */
static u8 stage1a_room3_visual_phase;
static u8 stage1a_room3_player_hidden;
static u8 stage1a_room3_hurt_sound_pending;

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

static void stage1a_draw_type2(u16 camera, u8 *next_slot)
{
  if (!stage1a_type2.active || !stage1a_type2.hp ||
      (stage1a_type2.hit_timer & 2)) return;
  const Stage1AType2Frame *frame =
    &stage1a_type2_frames[stage1a_type2.frame_index];
  s16 left = (stage1a_type2.x_q4 >> 4) + frame->origin_x - camera;
  s16 top = (stage1a_type2.y_q4 >> 4) + frame->origin_y -
            STAGE1A_ROOM3_TYPE2_DRAW_Y_OFFSET;
  if (left >= 320 || left + frame->width <= 0 ||
      top >= STAGE1A_ACTIVE_HEIGHT || top + frame->height <= 0)
    return;

  for (u8 i = 0; i < frame->layer_count; ++i) {
    if (*next_slot >= 80) return;
    const Stage1AType2Layer *layer =
      &stage1a_type2_layers[frame->first_layer + i];
    u8 slot = (*next_slot)++;
    if (slot) bios_sprlist[slot - 1].next = slot;
    bios_sprlist[slot].pos_x = 128 + left;
    bios_sprlist[slot].pos_y = 128 + top;
    bios_sprlist[slot].width = frame->width / 8 - 1;
    bios_sprlist[slot].height = frame->height / 8 - 1;
    bios_sprlist[slot].tile = STAGE1A_TYPE2_TILE_BASE + layer->tile_offset;
    bios_sprlist[slot].palette = layer->palette;
    bios_sprlist[slot].priority = 1;
    /* The packed descriptor is mirrored relative to the active path. */
    bios_sprlist[slot].h_flip = 1;
    bios_sprlist[slot].v_flip = 0;
    bios_sprlist[slot].next = slot + 1;
  }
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
  u16 tile_base, tile_offset_base = 0;

  if (room == 2 && stage1a_room2_script_tick >=
                   STAGE1A_ROOM2_SCRIPT_PALETTE_SWITCH_UPDATE) {
    for (u8 i = 0; i < STAGE1A_ROOM2_LATE_FRAME_COUNT; ++i) {
      const Stage1ARoom2LateFrame *candidate =
        &stage1a_room2_late_frames[i];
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
    const Stage1ARoom2LateAsset *late_asset =
      stage1a_room2_late_asset(object_type, frame_id);
    if (!late_asset) return;
    tile_base = late_asset->vdp_tile_base;
  } else {
    base_frame = stage1a_event_frame(room, object_type, frame_id);
    if (!base_frame) return;
    first_chunk = base_frame->first_chunk;
    chunk_count = base_frame->chunk_count;
    frame_width = base_frame->width;
    frame_flip = base_frame->horizontal_flip;
    frame_origin_x = base_frame->origin_x;
    frame_origin_y = base_frame->origin_y;
    if (room == 2) {
      if (object_type == 22)
        tile_base = STAGE1A_ROOM2_LATE_TYPE22_VDP_BASE;
      else if (object_type == 19)
        tile_base = STAGE1A_ROOM2_LATE_TYPE19_VDP_BASE;
      else
        tile_base = STAGE1A_ROOM2_LATE_TYPE20_VDP_BASE;
      tile_offset_base = base_chunks[first_chunk].tile_offset;
    } else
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
    if (tile_offset_base) tile_offset -= tile_offset_base;
    s16 chunk_screen_x = frame_flip
      ? frame_width - chunk_x - chunk_width : chunk_x;
    s16 origin_x = frame_flip
      ? -frame_origin_x - frame_width : frame_origin_x;
    s16 x = anchor_x + origin_x + chunk_screen_x;
    s16 y = anchor_y + frame_origin_y + chunk_y;
    if (x >= 320 || x + chunk_width <= 0 ||
        y >= STAGE1A_ACTIVE_HEIGHT || y + chunk_height <= 0)
      continue;

    u8 slot = *next_slot;
    if (slot) bios_sprlist[slot - 1].next = slot;
    bios_sprlist[slot].pos_x = 128 + x;
    bios_sprlist[slot].pos_y = 128 + y;
    bios_sprlist[slot].width = chunk_width / 8 - 1;
    bios_sprlist[slot].height = chunk_height / 8 - 1;
    bios_sprlist[slot].tile = tile_base + tile_offset;
    bios_sprlist[slot].palette = palette_line;
    bios_sprlist[slot].priority = 1;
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
  const Stage1AEventFrame *frame =
    stage1a_event_frame(2, object_type, frame_id);
  if (!frame) return;
  const Stage1AEventChunk *chunk = &stage1a_event_chunks[frame->first_chunk];
  u16 vdp_tile_base, tile_capacity;
  if (object_type == 22) {
    vdp_tile_base = STAGE1A_ROOM2_LATE_TYPE22_VDP_BASE;
    tile_capacity = STAGE1A_ROOM2_LATE_TYPE22_VDP_CAPACITY;
  } else if (object_type == 19) {
    vdp_tile_base = STAGE1A_ROOM2_LATE_TYPE19_VDP_BASE;
    tile_capacity = STAGE1A_ROOM2_LATE_TYPE19_VDP_CAPACITY;
  } else if (object_type == 20) {
    vdp_tile_base = STAGE1A_ROOM2_LATE_TYPE20_VDP_BASE;
    tile_capacity = STAGE1A_ROOM2_LATE_TYPE20_VDP_CAPACITY;
  } else {
    return;
  }
  u8 palette_mask = 0;
  for (u8 n = 0; n < frame->chunk_count; ++n)
    palette_mask |= 1 << stage1a_event_chunks[frame->first_chunk + n].palette;
  u8 palette_layers = 0;
  for (u8 line = 0; line < 4; ++line)
    if (palette_mask & (1 << line)) ++palette_layers;
  u16 tile_count = (((u16)frame->width * frame->height) >> 6) *
                   palette_layers;
  if (!tile_count || tile_count > tile_capacity ||
      chunk->tile_offset + tile_count > STAGE1A_ROOM2_EVENT_TILE_COUNT)
    return;
  stage1a_upload_word_ram_tiles(vdp_tile_base,
    res_stage1a_room2_event_tiles + (u32)chunk->tile_offset * 32,
    tile_count);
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
      STAGE1A_ROOM2_SCRIPT_PALETTE_SWITCH_UPDATE) {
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
  if (actor->type19_frame)
    stage1a_draw_event_frame(2, 19, actor->type19_frame,
      STAGE1A_ROOM2_TYPE19_SCREEN_X, actor->type19_y, next_slot);
  if (actor->flags & STAGE1A_ROOM2_ACTOR_REPLAY_TYPE20_ACTIVE)
    stage1a_draw_event_frame(2, 20, actor->type20_frame,
      STAGE1A_ROOM2_TYPE20_SCREEN_X, actor->type20_y, next_slot);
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
enum { STAGE1A_ROOM3_PCE_VDC_SCROLL_Y = 56 };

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

static void stage1a_draw_posture(u8 pose, s16 x, s16 y, u8 flip, u8 *next_slot)
{
  const Stage1APostureFrame *frame = &stage1a_posture_frames[pose];
  for (u8 i = 0; i < frame->count; ++i) {
    const Stage1APosturePiece *piece = &stage1a_posture_pieces[frame->first + i];
    s16 offset_x = flip ? -piece->x - piece->width : piece->x;
    stage1a_draw_sprite(STAGE1A_POSTURE_TILE_BASE + piece->tile,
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
    stage1a_draw_action_piece(asset, left, (s16)y + item->y, flip, next_slot);
  }
}

static void stage1a_draw_wave(u16 camera, u8 *next_slot)
{
  if (!stage1a_wave.ticks) return;
  s16 left = stage1a_wave.x - (s16)camera - 8;
  u8 flip = stage1a_wave.dx < 0;
  stage1a_draw_action_piece(&stage1a_action_assets[STG1A_WAVE_LOWER_ASSET], left,
                            stage1a_wave.y, flip, next_slot);
  stage1a_draw_action_piece(&stage1a_action_assets[STG1A_WAVE_UPPER_ASSET], left,
                            stage1a_wave.y - 32, flip, next_slot);
}

static void stage1a_draw_room3_static_sprite(u16 camera_x, u8 *next_slot)
{
  if (*next_slot >= 80) return;
  const Stage1AActionAsset *asset =
    &stage1a_action_assets[STAGE1A_AREA4_STATIC_SPRITE_ID];
  u8 slot = *next_slot;
  if (slot) bios_sprlist[slot - 1].next = slot;
  bios_sprlist[slot].pos_x = 128 + STAGE1A_AREA4_STATIC_SPRITE_X - camera_x;
  bios_sprlist[slot].pos_y = 128 + STAGE1A_AREA4_STATIC_SPRITE_Y;
  bios_sprlist[slot].width = asset->width / 8 - 1;
  bios_sprlist[slot].height = asset->height / 8 - 1;
  bios_sprlist[slot].tile = STAGE1A_ACTION_TILE_BASE + asset->tile_offset;
  bios_sprlist[slot].palette = asset->palette;
  bios_sprlist[slot].priority = 1;
  bios_sprlist[slot].h_flip = 0;
  bios_sprlist[slot].v_flip = 0;
  bios_sprlist[slot].next = slot + 1;
  ++*next_slot;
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

static void stage1a_update_room0_stream(u16 camera_x, u16 blank)
{
  u16 camera_column = camera_x >> 3;
  while (stage1a_stream_base_column < camera_column) {
    stage1a_write_stream_column(res_stage1a_room0_stream_map,
      STAGE1A_ROOM0_STREAM_COLS, STAGE1A_ROOM0_STREAM_ROWS,
      stage1a_stream_base_column + 64, blank);
    ++stage1a_stream_base_column;
  }
  while (stage1a_stream_base_column > camera_column) {
    --stage1a_stream_base_column;
    stage1a_write_stream_column(res_stage1a_room0_stream_map,
      STAGE1A_ROOM0_STREAM_COLS, STAGE1A_ROOM0_STREAM_ROWS,
      stage1a_stream_base_column, blank);
  }
}

static u16 stage1a_camera_for_room0(u16 world_x)
{
  if (world_x <= 143) return 0;
  u16 camera = ((world_x - 143) >> 4) << 4;
  return camera > STAGE1A_ROOM0_CAMERA_MAX ?
    STAGE1A_ROOM0_CAMERA_MAX : camera;
}

static u16 stage1a_camera_for_room3(u16 world_x, u16 camera_x)
{
  /* The PCE trace keeps Valis in a 112–143 pixel horizontal dead zone. */
  u16 screen_x = world_x > camera_x ? world_x - camera_x : 0;
  if (screen_x > STAGE1A_ROOM3_CAMERA_RIGHT)
    camera_x = world_x - STAGE1A_ROOM3_CAMERA_RIGHT;
  else if (screen_x < STAGE1A_ROOM3_CAMERA_LEFT)
    camera_x = world_x > STAGE1A_ROOM3_CAMERA_LEFT ?
      world_x - STAGE1A_ROOM3_CAMERA_LEFT : 0;
  return camera_x > STAGE1A_ROOM3_CAMERA_MAX ?
    STAGE1A_ROOM3_CAMERA_MAX : camera_x;
}

static void stage1a_run_down_step(u16 *x, u8 *x_fraction, u8 flip)
{
  /* Native left-dash updates 32..56 clamp at 16, retaining dash speed.
   * $4D68..$4D84 clears the fraction only when crossing that boundary. */
  if (flip) {
    if (*x < STAGE1A_ROOM3_LEFT_X + 2) {
      *x = STAGE1A_ROOM3_LEFT_X;
      *x_fraction = 0;
    } else {
      *x -= 2;
    }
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
  vdp_data_16 = 0;
  vdp_data_16 = (u16)scroll_y;
}

static void stage1a_write_room2_script_map(u8 map_index, u16 map_base)
{
  const u32 *map = (const u32 *)(res_stage1a_room2_script_maps +
    (u32)map_index * STAGE1A_ROOM2_SCRIPT_MAP_BYTES);
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  for (u8 row = 0; row < STAGE1A_ROOM_ROWS; ++row) {
    vdp_ctrl_32 = to_vdp_addr(map_base +
      VDP_PLANE_POS(0, row, Width64)) | VRAM_W;
    for (u8 column = 0; column < STAGE1A_ROOM_COLS / 2; ++column)
      vdp_data_32 = *map++;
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
        stage1a_room2_script_updates[pending_map_index])
    return;

  /* Run immediately after VBlank wait, before visible lines are scanned. */
  stage1a_set_plane_b_base(stage1a_room2_script_pending_map_base);
  stage1a_set_plane_a_base(stage1a_room2_script_pending_map_base);
  stage1a_room2_script_active_map_base =
    stage1a_room2_script_pending_map_base;
  stage1a_room2_script_map_index = pending_map_index;
  stage1a_room2_script_pending_map_index = 0xFF;
}

static void stage1a_update_room2_script(void)
{
  if (stage1a_room2_script_tick < STAGE1A_ROOM2_SCRIPT_DURATION)
    ++stage1a_room2_script_tick;
  if (stage1a_room2_script_tick ==
      STAGE1A_ROOM2_SCRIPT_SPRITE_PALETTE_RESTORE_UPDATE)
    bios_load_pal_update((Palette *)room_palettes[2]);
  u8 next_map_index = stage1a_room2_script_map_index + 1;
  if (next_map_index < STAGE1A_ROOM2_SCRIPT_MAP_COUNT) {
    u16 next_map_update =
      stage1a_room2_script_updates[next_map_index];
    if (stage1a_room2_script_pending_map_index == 0xFF &&
        stage1a_room2_script_tick + 1 >= next_map_update) {
      u16 inactive_map_base = stage1a_room2_script_active_map_base ==
        BIOS_VDP_DEFAULT_PLANEA ? BIOS_VDP_DEFAULT_PLANEB :
                                  BIOS_VDP_DEFAULT_PLANEA;
      /* Keep both planes on the current map while the next map is uploaded. */
      stage1a_set_vertical_scroll(0);
      stage1a_set_plane_b_base(stage1a_room2_script_active_map_base);
      stage1a_write_room2_script_map(next_map_index, inactive_map_base);
      stage1a_room2_script_pending_map_index = next_map_index;
      stage1a_room2_script_pending_map_base = inactive_map_base;
      if (next_map_index == STAGE1A_ROOM2_SCRIPT_PALETTE_SWITCH_MAP)
        bios_load_pal_update((Palette *)res_stage1a_room2_script_pal_late);
    }
  }
}

static void stage1a_draw_room2_script_sprites(u8 *next_slot)
{
  for (u8 i = 0; i < STAGE1A_ROOM2_SCRIPT_SPRITE_COUNT; ++i) {
    const Stage1ARoom2ScriptSprite *frame =
      &stage1a_room2_script_sprites[i];
    if (frame->update != stage1a_room2_script_tick) continue;
    if (*next_slot >= 80) return;
    u8 slot = *next_slot;
    if (slot) bios_sprlist[slot - 1].next = slot;
    bios_sprlist[slot].pos_x = 128 + frame->x;
    bios_sprlist[slot].pos_y = 128 + frame->y;
    bios_sprlist[slot].width = 3;
    bios_sprlist[slot].height = 3;
    bios_sprlist[slot].tile = STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_BASE +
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
  if (room == 0 || room == 3) return 208;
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
  /* Area 2 still applies the four-unit step when reversing near a stop. */
  if ((pad & PAD_RIGHT) && !(pad & PAD_LEFT)) {
    *flip = 0;
    if (*x_speed < (room == 1 ? -4 : 0)) *x_speed = 20;
    else if (*x_speed < 20) *x_speed += 4;
    if (*x_speed > 20) *x_speed = 20;
  } else if ((pad & PAD_LEFT) && !(pad & PAD_RIGHT)) {
    *flip = 1;
    if (*x_speed >= (room == 1 ? 4 : 1)) *x_speed = -20;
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
  if (room == 3 && (*x > STAGE1A_ROOM3_WALL_X ||
      (previous_x == STAGE1A_ROOM3_WALL_X && *x_speed > 0))) {
    *x = STAGE1A_ROOM3_WALL_X;
    *x_fraction = 0;
    *x_speed = 0;
  }
  if (room == 3 && *x < STAGE1A_ROOM3_LEFT_X) {
    *x = STAGE1A_ROOM3_LEFT_X;
    *x_fraction = 0;
  }

  /* Area 2 samples support at the position entering the source update. */
  u16 floor = stage1a_floor_y(room, room == 1 ? previous_x : *x);
  if (*grounded && (floor == 0xFFFF || *y < floor)) *grounded = 0;
  u8 jumping_now = 0;
  if (jump_hit && *grounded && !(room == 3 && (pad & PAD_DOWN))) {
    *y_speed = -5;
    *grounded = 0;
    *jump_hold_updates = 0;
    jumping_now = 1;
  }

  if (!*grounded) {
    if ((room == 1 || room == 3) && floor != 0xFFFF && *y >= floor && *y_speed > 0) {
      *y = floor;
      *y_speed = 0;
      *grounded = 1;
      *jump_hold_updates = 0;
      return;
    }
    if (jumping_now) {
      *jump_hold_updates = room == 3 ? STAGE1A_PCE_JUMP_HOLD_MAX - 1 : 1;
    } else if (room == 3) {
      /* Native $239B counts down from 18. $4858 cancels it on I release;
       * DOWN with I held preserves it. $49AB restores -5 even after the
       * apex, provided I stayed held and its remaining sustain is nonzero. */
      if (!(pad & PAD_B)) *jump_hold_updates = 0;
      if ((pad & PAD_B) && !(pad & PAD_DOWN) && !jump_hit && *jump_hold_updates) {
        --*jump_hold_updates;
        *y_speed = -5;
      } else if (*y_speed < 127) {
        ++*y_speed;
        if (*y_speed == 0) *y_speed = 1;
      }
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
      if (room != 1 && room != 3 && floor != 0xFFFF && *y <= floor && *y + dy >= floor) {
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
  if (room == 3 && stage1a_room2_script_tick == STAGE1A_ROOM2_SCRIPT_DURATION)
    stage1a_upload_base_tiles(); /* Area 3 temporarily reuses base patterns. */
  if (room == 2)
    bios_load_pal_update((Palette *)res_stage1a_room2_script_intro_pal);
  else if (room != 3)
    bios_load_pal_update((Palette *)room_palettes[room]);
  if (room == 1) {
    stage1a_upload_word_ram_tiles(STAGE1A_EVENT_TILE_BASE, res_stage1a_room1_event_tiles,
                                 STAGE1A_ROOM1_EVENT_TILE_COUNT);
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM1_WALK_TILE_BASE, res_stage1a_room1_walk_tiles,
                                 STAGE1A_ROOM1_WALK_TILE_COUNT);
  }
  if (room == 3) {
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM3_WALK_TILE_BASE, res_stage1a_room3_walk_tiles,
                                 STAGE1A_ROOM1_WALK_TILE_COUNT);
    stage1a_upload_word_ram_tiles(STAGE1A_POSTURE_TILE_BASE, res_stage1a_native_postures,
                                 STAGE1A_POSTURE_TILE_COUNT);
  }
  if (room == 2 && STAGE1A_ROOM2_SCRIPT_TILE_COUNT)
    bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(
                             STAGE1A_ROOM2_SCRIPT_TILE_BASE)),
                           res_stage1a_room2_script_tiles,
                           STAGE1A_ROOM2_SCRIPT_TILE_COUNT * 16);
  if (room == 2 && STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_COUNT)
    bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(
                             STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_BASE)),
                           res_stage1a_room2_script_sprites,
                           STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_COUNT * 16);
  /* PCE II maps to source $22=$02; this action sequence is area 4 only. */
  if (room == 3 && STAGE1A_ACTION_TILE_COUNT)
    bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(
                             STAGE1A_ACTION_TILE_BASE)),
                           res_stage1a_action_sprites,
                           STAGE1A_ACTION_TILE_COUNT * 16);
  if (room == 3 && STAGE1A_TYPE2_TILE_COUNT)
    bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(
                             STAGE1A_TYPE2_TILE_BASE)),
                           res_stage1a_type2_sprites,
                           STAGE1A_TYPE2_TILE_COUNT * 16);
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
    stage1a_write_room2_script_map(0,
                                   stage1a_room2_script_active_map_base);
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
  } else if (room == 3 && STAGE1A_ROOM3_STREAM_COLS) {
    for (u16 column = 0; column < 64; ++column)
      stage1a_write_stream_column(res_stage1a_room3_stream_map,
        STAGE1A_ROOM3_STREAM_COLS, STAGE1A_ROOM3_STREAM_ROWS,
        column, blank);
  } else {
    bios_load_map(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA) | VRAM_W,
                  STAGE1A_ROOM_COLS - 1, STAGE1A_ROOM_ROWS - 1,
                  room_maps[room]);
  }
  if (room != 2)
    bios_load_map(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB) | VRAM_W,
                  STAGE1A_STATE_HUD_COLS - 1, STAGE1A_STATE_HUD_ROWS - 1,
                  room_huds[room]);
  stage1a_set_vertical_scroll(room == 3 ? 0 : -16);
  stage1a_set_scroll(0);
  if (room == 0 || room == 3) stage_items_upload();
  if (room == 3) {
    stage1a_type2 = (Stage1AFlyer){0};
    stage1a_wave = (Stage1AWave){0};
    /* Recorded area-3 -> area-4 entry has $22D0=4. CONTINUE restarts this
     * visual phase; the campaign checkpoint does not store the PCE clock. */
    stage1a_room3_visual_phase = 4;
    stage1a_room3_player_hidden = 0;
    stage1a_room3_hurt_sound_pending = 0;
    /* Queue CRAM only after the tile and map writes have finished. */
    bios_load_pal_update((Palette *)res_stage1a_room3_type2_pal);
    /* The main loop reveals the room after the first SAT has been published. */
    return;
  }
  if (room == 2) {
    /* Publish an empty SAT before revealing the new map and palette together. */
    stage1a_hide_sprites();
    bios_copy_sprlist();
    bios_vblank_wait_default();
  }
  bios_vdp_disp_enable();
}

void main(void)
{
  u8 room = 0, flip = 0;
  u16 x = 32, y = 208;
  u16 saved_x = 0, saved_y = 0;
  u16 blank = STAGE1A_STATE_TILE_COUNT + 4 * 48;
  u8 x_fraction = 0, grounded = 1, jump_hold_updates = 0;
  u8 action_delay = 0, action_pose = 0, room3_air_pose = STAGE1A_POSTURE_JUMP;
  u8 room3_jump_pose_latched = 0, room3_jump_pose_override = 0;
  u8 source_phase = 0, action_tick = 0;
  u8 room1_walk_tick = 0, room1_air_pose = 0;
  u8 room3_walk_tick = 0;
  enum { ROOM3_DRAW_FIRST_SAT, ROOM3_WAIT_FOR_VBLANK, ROOM3_VISIBLE };
  u8 room3_reveal = ROOM3_DRAW_FIRST_SAT;
  u8 player_hp;
  u8 action_charge = 0, run_down_window = 0;
  s8 x_speed = 0, y_speed = 0;
  u16 camera_x = 0;
  u16 room3_exit_ticks = 0;

  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage1a_display_registers);
  bios_vdp_disp_disable();
  stage1a_upload_base_tiles();
  /* Static room BATs begin at PCE row 7; area 4's stream is viewport-relative. */
  stage1a_set_vertical_scroll(-16);

  if (engine_resume_position(FILE_STAGE1A_MMD, &saved_x, &saved_y)) {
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
    grounded = ((room < 2 || room == 3) &&
                stage1a_floor_y(room, x) == y);
  }
  stage_items_begin(FILE_STAGE1A_MMD, &player_hp);
  stage1a_load_room(room, blank);
  if (room == 3) camera_x = stage1a_camera_for_room3(x, camera_x);

  for (;;)
  {
    bios_vblank_wait_default();
    if (room == 3 && room3_reveal == ROOM3_WAIT_FOR_VBLANK) {
      bios_vdp_disp_enable();
      room3_reveal = ROOM3_VISIBLE;
    }
    if (room == 2) {
      stage1a_commit_room2_script_map();
      /* The BIOS just copied the SAT from the previous iteration. Upload
       * the tiles for that same script tick before advancing the actors. */
      stage1a_commit_room2_actor_tiles();
    }
    u16 previous_x = x, previous_y = y;
    u16 pad = bios_joy1_hold;
    u8 cast = stage_spell_input() && campaign_items.mana >= item_spell_cost(campaign_items.magic);
    u8 weapon_edge = !cast && (bios_joy1_hit & (PAD_A | PAD_C));
    u8 run_down_combo = room == 3 &&
      (bios_joy1_hit & PAD_START) && (pad & PAD_DOWN);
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
      u8 attack_was_active = action_tick != 0;
      u8 previous_action_pose = action_pose;
      if (room == 3) {
        /* Native PSG starts on the update after the contact sets $24EB.
         * The sample is preloaded; this does not wait for a CD transfer. */
        if (stage1a_room3_hurt_sound_pending) {
          stage1a_room3_hurt_sound_pending = 0;
          engine_audio_command(CMD_PLAY_SFX, CITY_SFX_PLAYER_HURT);
        }
        ++stage1a_room3_visual_phase;
        stage1a_room3_player_hidden = stage1a_type2.player_hit_timer &&
                                      !(stage1a_room3_visual_phase & 2);
        /* $4821/$4830 change facing before the grounded attack gate.
         * The wave uses this direction even on the initial II edge. */
        if (run_down_window <= 1) {
          if (pad & PAD_LEFT) flip = 1;
          else if (pad & PAD_RIGHT) flip = 0;
        }
        if (run_down_window <= 1 && action_charge < STG1A_ACTION_CHARGE_MAX)
          ++action_charge;
        if (run_down_window > 1) {
          --run_down_window;
          stage1a_run_down_step(&x, &x_fraction, flip);
          dash_this_update = 1;
        } else {
          /* $47FD sees the decremented dash timer: its first zero update
           * already accepts II. $486B skips RUN+DOWN while airborne;
           * $487A falls through to II when the charge gate rejects a dash. */
          run_down_window = 0;
          if (update == 0 && run_down_combo && grounded &&
              action_charge == STG1A_ACTION_CHARGE_MAX) {
            run_down_window = 32;
            action_charge = 0;
            action_tick = 0;
            x_speed = flip ? -24 : 24;
            stage1a_run_down_step(&x, &x_fraction, flip);
            dash_this_update = 1;
          } else if (!action_tick && update == 0 && weapon_edge) {
            action_tick = 1;
            stage1a_wave_start(&stage1a_wave, x, y, flip,
                               action_charge == STG1A_ACTION_CHARGE_MAX);
            action_charge = 0;
            engine_audio_command(CMD_PLAY_SFX, CITY_SFX_SWORD);
          }
        }
      }
      u8 was_grounded = grounded;
      if ((room < 2 || room == 3) && !dash_this_update)
        stage1a_source_step(room, &x, &y, &x_fraction, &x_speed, &y_speed,
                           &grounded, &jump_hold_updates,
                           /* $47C9 keeps friction/motion during the sword
                            * animation; a grounded swing blocks acceleration.
                            * Its first update still samples direction before
                            * setting the attack flag at $48AF. */
                           attack_was_active && grounded ?
                             pad & ~(PAD_LEFT | PAD_RIGHT) : pad,
                           (room == 3 || !action_tick) && update == 0 && (bios_joy1_hit & PAD_B), &flip);
      if (room == 1) {
        /* A subpixel step can leave X unchanged while the walk still advances. */
        if (grounded) {
          room1_air_pose = 0;
          if (!x_speed) room1_walk_tick = 0;
          else if (++room1_walk_tick > STAGE1A_ROOM1_WALK_TICKS) room1_walk_tick = 1;
        } else if (was_grounded && y_speed < 0) {
          room1_walk_tick = 0;
          room1_air_pose = STAGE1A_ROOM1_JUMP_FRAME;
        } else if (y_speed >= 16 || (room1_air_pose == STAGE1A_ROOM1_JUMP_FRAME && y_speed >= 2)) {
          room1_air_pose = STAGE1A_ROOM1_FALL_FRAME;
        }
      }
      if (room == 3) {
        /* $4FC4 selects the attack posture after movement. The initial jump
         * still has the grounded collision flag; $50B2 preserves the current
         * phase and its countdown, skipping the decrement on a posture switch. */
        if (was_grounded && !grounded && y_speed < 0)
          room3_jump_pose_latched = 1;
        action_pose = !grounded && !was_grounded ? 2 :
          (grounded && (pad & PAD_DOWN) && !(pad & (PAD_LEFT | PAD_RIGHT)) ? 1 : 0);
        if (action_tick) {
          if (!attack_was_active) {
            action_delay = stage1a_attack_durations[action_pose][0];
          } else if (action_pose == previous_action_pose && !--action_delay) {
            if (++action_tick > 4) action_tick = 0;
            else action_delay = stage1a_attack_durations[action_pose][action_tick - 1];
          }
        }
        /* $503F clears the jump-animation flag only outside an attack, after
         * choosing its pose. A swing that lands therefore ends with one jump
         * pose on the floor before returning to idle/crouch. */
        room3_jump_pose_override = room3_jump_pose_latched && !action_tick;
        if (room3_jump_pose_override && y_speed >= 0)
          room3_jump_pose_latched = 0;
        if (grounded || was_grounded)
          room3_air_pose = STAGE1A_POSTURE_JUMP;
        else if (!attack_was_active && y_speed >= 2)
          room3_air_pose = STAGE1A_POSTURE_FALL;
        if (!grounded || !x_speed ||
            ((pad & PAD_DOWN) && !(pad & (PAD_LEFT | PAD_RIGHT))))
          room3_walk_tick = 0;
        else if (!action_tick && !dash_this_update) {
          if (!room3_walk_tick)
            room3_walk_tick = STAGE1A_ROOM3_WALK_FIRST_TICK;
          else if (++room3_walk_tick > STAGE1A_ROOM1_WALK_TICKS)
            room3_walk_tick = 1;
        }
        stage1a_flyer_step(&stage1a_type2, &x);
        u8 hp_before_contact = player_hp;
        u8 impact = stage1a_flyer_contact(&stage1a_type2, x, y,
                                         grounded && (pad & PAD_DOWN),
                                         dash_this_update, flip, &player_hp);
        impact |= stage1a_wave_step(&stage1a_wave, &stage1a_type2,
                                   stage1a_camera_for_room3(x, camera_x));
        if (player_hp < hp_before_contact)
          stage1a_room3_hurt_sound_pending = 1;
        else if (impact)
          engine_audio_command(CMD_PLAY_SFX, CITY_SFX_HIT);
        if (!player_hp) {
          campaign_items.hp = player_hp;
          campaign_lose_life();
          player_hp = campaign_items.hp;
          if (stage_items_game_over()) return;
          x = stage1a_player_spawn_x[room];
          y = stage1a_player_spawn_y[room];
          camera_x = 0;
          flip = action_tick = action_charge = run_down_window = 0;
          x_fraction = jump_hold_updates = 0;
          x_speed = y_speed = 0;
          room3_walk_tick = 0;
          room3_jump_pose_latched = room3_jump_pose_override = 0;
          grounded = 1;
          stage1a_type2 = (Stage1AFlyer){0};
          stage1a_wave = (Stage1AWave){0};
        }
        room3_exit_ticks = x >= STAGE1A_ROOM3_EXIT_START_X ? room3_exit_ticks + 1 : 0;
      }
      stage1a_update_event_objects(room);
      if (room == 2) stage1a_update_room2_script();
    }

    if (room == 2 && stage1a_room2_script_tick >=
                     STAGE1A_ROOM2_SCRIPT_DURATION) {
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
        (room == 1 && y >= STAGE1A_ROOM1_EXIT_Y)) {
      ++room;
      x = stage1a_player_spawn_x[room];
      y = stage1a_player_spawn_y[room];
      x_fraction = jump_hold_updates = 0;
      x_speed = y_speed = 0;
      grounded = room >= 2;
      flip = 0;
      action_tick = 0;
      stage1a_load_room(room, blank);
    }

    if (room == 3 && room3_exit_ticks > STAGE1A_ROOM3_EXIT_DELAY) {
      bios_vblank_wait_default(); /* Let the preceding SAT finish its frame. */
      bios_vdp_disp_disable();
      engine_transition_scene(FILE_STAGE2_MMD, FILE_STAGE2_MMD, 32, 160,
                              &next_module);
      return;
    }

    u16 camera = 0;
    if (room == 0) {
      camera_x = stage1a_camera_for_room0(x);
      camera = camera_x;
      stage1a_update_room0_stream(camera, blank);
      stage1a_set_scroll(camera);
    } else if (room == 3) {
      camera_x = stage1a_camera_for_room3(x, camera_x);
      camera = camera_x;
      stage1a_set_scroll(0);
    }

    u8 pose = !grounded ? 3 :
      ((x == previous_x && y == previous_y) ? 0 : 1 + ((x >> 4) & 1));
    if (room == 2) {
      u8 sprite_end = 0;
      stage1a_draw_room2_script_sprites(&sprite_end);
      stage1a_draw_event_sprites(room, &sprite_end);
      if (sprite_end) bios_sprlist[sprite_end - 1].next = 0;
      else stage1a_hide_sprites();
    } else {
      u8 items_active = room == 0 || room == 3;
      if (items_active && cast && !magic_fx) stage_items_cast(x, y - 24);
      stage_items_tick(room, x, y, &player_hp, items_active, !flip, weapon_edge);
      u8 sprite_end = 0;
      /* Native SAT publishes the wave before Valis. This matters where the
       * projectile crosses the extended sword/arm during updates 5--8. */
      if (room == 3) stage1a_draw_wave(camera, &sprite_end);
      u8 player_sprite_first = sprite_end;
      u8 hurt_age = STG1A_PLAYER_HURT_TICKS -
                    stage1a_type2.player_hit_timer;
      u8 hurt_animation = room == 3 && hurt_age &&
                          hurt_age <= STAGE1A_ACTION_HURT_FRAME_COUNT;
      if (room == 1) {
        u8 room_pose = room1_air_pose ? room1_air_pose : stage1a_room1_walk_ticks[room1_walk_tick];
        stage1a_draw_player_pieces(STAGE1A_ROOM1_WALK_TILE_BASE, x, y,
                                  room_pose, flip, &sprite_end);
      } else if (hurt_animation) {
        stage1a_draw_action_sprites(
          STAGE1A_ACTION_HURT_FRAME_FIRST + hurt_age - 1,
          x, y, camera, flip, &sprite_end);
      } else if (room == 3 && run_down_window) {
        u8 frame = STAGE1A_ACTION_RUNDOWN_FRAME_FIRST +
          STAGE1A_ACTION_RUNDOWN_FRAME_COUNT - run_down_window;
        stage1a_draw_action_sprites(frame, x, y, camera, flip,
                                    &sprite_end);
      } else if (action_tick) {
        if (action_pose)
          stage1a_draw_posture(2 + (action_pose - 1) * 4 + action_tick - 1,
                              (s16)x - (s16)camera, y, flip, &sprite_end);
        else
          stage1a_draw_action_sprites(stage1a_standing_attack_frames[action_tick - 1],
                                      x, y, camera, flip, &sprite_end);
      } else if (room == 3 && room3_jump_pose_override) {
        stage1a_draw_posture(STAGE1A_POSTURE_JUMP, (s16)x - (s16)camera,
                            y, flip, &sprite_end);
      } else if (room == 3 && grounded && (pad & PAD_DOWN) &&
                 !(pad & (PAD_LEFT | PAD_RIGHT))) {
        /* Native uncharged RUN+DOWN keeps the crouch: PCE pattern 656,
         * 32x32 at (-16,-40), already packed as action asset 20. */
        stage1a_draw_action_piece(&stage1a_action_assets[20],
                                  (s16)x - (s16)camera - 16,
                                  (s16)y - 40, flip, &sprite_end);
      } else if (room == 3 && grounded) {
        stage1a_draw_player_pieces(STAGE1A_ROOM3_WALK_TILE_BASE,
                                  (s16)x - (s16)camera, y,
                                  stage1a_room1_walk_ticks[room3_walk_tick],
                                  flip, &sprite_end);
      } else if (room == 3) {
        stage1a_draw_posture(room3_air_pose, (s16)x - (s16)camera, y, flip, &sprite_end);
      } else {
        s16 origin_x = flip ? 40 : 8;
        s16 origin_y = room == 3 ? STAGE1A_ROOM3_PCE_VDC_SCROLL_Y : 32;
        if (sprite_end) bios_sprlist[sprite_end - 1].next = sprite_end;
        draw_actor(sprite_end, STAGE1A_STATE_TILE_COUNT + pose * 48,
                   (s16)x - (s16)camera - origin_x, (s16)y - origin_y,
                   64, 48, 3, flip, 1, sprite_end + 3);
        sprite_end += 4;
      }
      if (room == 3) {
        if (stage1a_room3_player_hidden)
          for (u8 i = player_sprite_first; i < sprite_end; ++i) bios_sprlist[i].pos_y = 0;
        stage1a_draw_room3_static_sprite(camera, &sprite_end);
        stage1a_draw_type2(camera, &sprite_end);
      }
      stage1a_draw_event_sprites(room, &sprite_end);
      if (sprite_end) bios_sprlist[sprite_end - 1].next = 0;
      if (sprite_end && items_active) stage_items_draw(sprite_end - 1, room, camera, 0, 320);
    }
    bios_copy_sprlist();
    if (room == 3 && room3_reveal == ROOM3_DRAW_FIRST_SAT)
      room3_reveal = ROOM3_WAIT_FOR_VBLANK;
    if ((bios_joy1_hit & PAD_START) && !run_down_combo) {
      engine_save_position(FILE_STAGE1A_MMD,
                           STAGE1A_SAVE_MARK | ((u16)room << 11) |
                             (x & 0x07FF), y);
      next_module = FILE_GAME_MMD;
      return;
    }
  }
}
