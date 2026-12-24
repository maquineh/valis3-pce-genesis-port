/* This translation unit is linked only into the playable Stage 1A MMD. */
#include "stage1a_player.h"
#include "stage1a_events.h"

extern const u8 stage1a_patterns[], stage1a_sequences[], stage1a_poses[];
extern const u8 stage1a_actor_sequences[];
extern const u16 stage1a_hud_tiles[], stage1a_hud_maps[], stage1a_hud_digits[], stage1a_hud_charge[];
extern const u16 stage1a_opening_dialogue[];
extern const u16 stage1a_room1_timeline[], stage1a_room2_timeline[];
extern const u16 stage1a_room2_cache[];
extern const u16 stage1a_hostile_tiles[], stage1a_hostile_palette[];
extern const u16 stage1a_player_cache[];
extern const u8 stage1a_player_cache_lookup[];
extern const u16 scene_hud_tile_count;
extern void cd_sfx(u16 effect);
extern const u8 stage1a_properties[], stage1a_responses[];
extern const u16 stage1a_sequence_index[], stage1a_pose_index[], stage1a_sprite_palettes[];
extern const u16 stage1a_actor_sequence_index[];

static Stage1aPlayer player;
static Stage1aEvents events;
static u16 sat_buffer[64 * 4], resident_pattern[64];
static u16 used_sprites;
static u16 effect_patterns[30], effect_pattern_count;
static u16 hud_base, remaining_seconds, clock_fraction, clock_delay;
static u16 last_hud_health = 0xffff, last_hud_seconds = 0xffff;
static u16 last_hud_charge = 0xffff;
static u8 trace_room_load, room1_actor, dialogue_visible, hide_player, world_preloaded, fixed_cache;
static u16 room1_actors[9], room1_render[6], room1_status[3];
typedef struct {
    s16 x, y;
    s8 vx;
    u8 remaining, damage;
} Stage1aWeapon;
static Stage1aWeapon weapons[10];
static u8 tracked_weapon_actors;
typedef struct {
    s32 x;                         /* 8.8 pixels, source speed 1.5 pixels */
    s16 y, vx;
    u8 active, age;
} Stage1aHostileShot;
static Stage1aHostileShot hostile_shots[10];
static u8 hostile_active_count;

static s16 hostile_pixel_x(const Stage1aHostileShot *shot)
{
#ifdef __m68k__
    const volatile u8 *bytes = (const volatile u8 *)&shot->x;
    return (s16)(((u16)bytes[1] << 8) | bytes[2]);
#else
    return (s16)(shot->x >> 8);
#endif
}

/* Read from main 68000 RAM at a frame boundary by the full-disc verifier.
 * Big-endian 16-bit words, signature V1AT. A 32-bit fixed-point X retains
 * the low byte that the PCE keeps outside its integer position fields. */
static volatile struct {
    u16 signature[2], frame, input, x_hi, x_lo, y, camera_x, camera_y;
    u16 vx, vy, airborne, attack, animation, pose, actors, first_record, ground;
    u16 actor_x, actor_y, actor_pose, actor_animation;
    u16 health, invulnerability, hurt;
    u16 weapon_x, weapon_y, weapon_remaining, actor_health, actor_dead;
    u16 seconds, clock_fraction;
    u16 charge;
    u16 script_a_x, script_a_y, script_a_pose, script_a_flags;
    u16 script_b_x, script_b_y, script_b_pose, script_b_flags;
    u16 hostile_count, hostile_x, hostile_y;
    u16 magic, prop0_value, prop0_record;
} frame_trace;

static u8 stage1a_cell_response(u8 cx, u8 cy)
{
    const u8 *grid = (const u8 *)scene_map_words;
    u8 page = grid[(cy & 0xf0) | (cx >> 4)];
    if (!page) return 0;
    u8 cell = grid[2304 + ((u16)(page - 1) << 8) + (cy & 15)*16 + (cx & 15)];
    u8 property = stage1a_properties[cell];
    return property < 19 ? stage1a_responses[property] : 0;
}

static const u8 *stage1a_sequence(u8 selector)
{
    return stage1a_sequences + stage1a_sequence_index[selector];
}

static void world_row(u16 x, u16 y)
{
    u16 tiles[64];
    for (u16 i = 0; i < 64; ++i) {
        u16 col = x + i;
        tiles[col & 63] = col < scene_width && y < scene_height
                        ? sgdk_terrain_tile(scene_map_words, col, y) : BLANK_TILE;
    }
    DMA_doCPUCopy(DMA_VRAM, tiles, PLANE_A + (y & 31)*128, 64, 2);
}

static void world_column(u16 x, u16 y)
{
    u16 tiles[32];
    for (u16 i = 0; i < 32; ++i) {
        u16 row = y + i;
        tiles[row & 31] = x < scene_width && row < scene_height
                        ? sgdk_terrain_tile(scene_map_words, x, row) : BLANK_TILE;
    }
    DMA_doCPUCopy(DMA_VRAM, tiles, PLANE_A + (x & 63)*2, 32, 128);
}

static void apply_world_scroll(void)
{
    u16 scroll_x = -player.cameraX, scroll_y = player.cameraY;
    DMA_doCPUCopy(DMA_VRAM, &scroll_x, HSCROLL, 1, 2);
    DMA_doCPUCopy(DMA_VSRAM, &scroll_y, 0, 1, 2);
}

static void world_scroll(s16 prev_x, s16 prev_y)
{
    const u16 x = (u16)player.cameraX >> 3, y = (u16)player.cameraY >> 3;
    if (prev_x < 0 || x > (prev_x >> 3) + 1 || x + 1 < (prev_x >> 3) ||
        y > (prev_y >> 3) + 1 || y + 1 < (prev_y >> 3)) {
        for (u16 i = 0; i < 32; ++i) world_row(x, y + i);
    } else {
        if (x != (prev_x >> 3)) world_column(x > (prev_x >> 3) ? x + WIDTH : x, y);
        if (y != (prev_y >> 3)) world_row(x, y > (prev_y >> 3) ? y + HEIGHT : y);
    }
    apply_world_scroll();
}

static u16 hud_word(u16 word)
{
    return (word & 0xf800) | (hud_base + (word & 0x07ff));
}

static void draw_hud(void)
{
    u16 health = player.health > 24 ? 24 : player.health;
    if (last_hud_health != health) {
        const u16 *map = stage1a_hud_maps + (u32)health * 192;
        u16 row[32];
        if (last_hud_health == 0xffff) {
            for (u16 y = 0; y < 6; ++y) {
                for (u16 x = 0; x < 32; ++x) row[x] = hud_word(map[y*32+x]);
                DMA_doCPUCopy(DMA_VRAM, row, PLANE_B + y*128, 32, 2);
            }
            last_hud_seconds = 0xffff;
            last_hud_charge = 0xffff;
        } else {
            for (u16 y = 2; y <= 3; ++y) {
                for (u16 x = 0; x < 12; ++x) row[x] = hud_word(map[y*32+4+x]);
                DMA_doCPUCopy(DMA_VRAM, row, PLANE_B + y*128 + 8, 12, 2);
            }
        }
        last_hud_health = health;
    }
    if (last_hud_seconds != remaining_seconds) {
        u16 digits[3] = {remaining_seconds / 100, remaining_seconds / 10 % 10, remaining_seconds % 10};
        u16 row[3];
        for (u16 y = 0; y < 2; ++y) {
            for (u16 x = 0; x < 3; ++x) row[x] = hud_word(stage1a_hud_digits[digits[x]*2+y]);
            DMA_doCPUCopy(DMA_VRAM, row, PLANE_B + (4+y)*128 + 54, 3, 2);
        }
        last_hud_seconds = remaining_seconds;
    }
    if (last_hud_charge != player.charge) {
        u16 row[11], charge = player.charge;
        const u16 *map = stage1a_hud_charge + charge*11;
        if (last_hud_charge == 0xffff || charge < last_hud_charge || charge > last_hud_charge+1) {
            for (u16 i = 0; i < 11; ++i) row[i] = hud_word(map[i]);
            DMA_doCPUCopy(DMA_VRAM, row, PLANE_B + 5*128 + 10, 11, 2);
        } else {
            u16 index = (charge-1)/4;
            row[0] = hud_word(map[index]);
            DMA_doCPUCopy(DMA_VRAM, row, PLANE_B + 5*128 + (5+index)*2, 1, 2);
        }
        last_hud_charge = charge;
    }
}

static void tick_clock(void)
{
    if (clock_delay) { --clock_delay; return; }
    if (!remaining_seconds && !clock_fraction) return;
    if (clock_fraction) --clock_fraction;
    else { --remaining_seconds; clock_fraction = 59; }
}

static void draw_stage_actors(void);

static void civilian_dialogue(u8 page, u8 show)
{
    u16 row[28];
    for (u16 y = 0; y < 10; ++y) {
        for (u16 x = 0; x < 28; ++x)
            row[x] = show ? hud_word(stage1a_opening_dialogue[page*280+y*28+x]) : BLANK_TILE;
        DMA_doCPUCopy(DMA_VRAM, row, PLANE_B + (y+7)*128 + 4, 28, 2);
    }
    dialogue_visible = show;
    draw_stage_actors();
}

static void draw_pose(u16 lookup, s16 x, s16 y, u8 face_left)
{
    const volatile u8 *record = stage1a_poses + stage1a_pose_index[lookup];
    u8 count = *record++;
    while (count-- && used_sprites < 64) {
        s16 dx = (s8)record[0], dy = (s8)record[1];
        u16 attr = ((u16)record[2] << 8) | record[3];
        record += 4;
        if (face_left) { dx = -16 - dx; attr ^= 0x800; }
        s16 sx = x + dx, sy = y + dy;
        if (sx <= -16 || sx >= 256 || sy <= -16 || sy >= 224) continue;
        u16 index = used_sprites++, tile = scene_tile_count + 4*index;
        u16 pattern = attr & 0x7ff;
        if (fixed_cache) {
            u16 cached = 0;
            while (cached < stage1a_room2_cache[0] && stage1a_room2_cache[cached+1] != pattern) ++cached;
            if (cached == stage1a_room2_cache[0]) { --used_sprites; continue; }
            tile = scene_tile_count + 4*cached;
        } else {
            u16 cached = hostile_active_count && lookup < 128 ? stage1a_player_cache_lookup[pattern] : 255;
            if (cached < stage1a_player_cache[0]) {
                tile = hud_base + scene_hud_tile_count + 48 + 4*cached;
            } else if (resident_pattern[index] != pattern) {
                DMA_doCPUCopy(DMA_VRAM, (void *)(stage1a_patterns + (u32)pattern*32),
                              tile*32, 64, 2);
                resident_pattern[index] = pattern;
            }
        }
        u16 *sat = sat_buffer + 4*index;
        sat[0] = (u16)(128 + sy);
        sat[1] = 0x0500 | (index + 1);
        sat[2] = (dialogue_visible ? 0 : 0x8000) | (attr & 0x7800) | tile;
        sat[3] = (u16)(128 + sx);
    }
}

static void draw_hostile_pose(u8 phase, s16 x, s16 y, u8 flip)
{
    static const s16 dxs[4] = {-16, -7, 1, 8}, dys[4] = {-32, -32, -16, -16};
    static const u16 offsets[4] = {0, 0, 8, 12};
    for (u16 part = 0; part < 4 && used_sprites < 64; ++part) {
        s16 dx = dxs[part], dy = dys[part];
        u16 attr = (stage1a_hostile_palette[0] << 13) |
                   ((phase == 2 && part >= 2) ? 0x1800 : 0);
        if (flip) { dx = -16-dx; attr ^= 0x800; }
        s16 sx = x+dx, sy = y+dy;
        if (sx <= -16 || sx >= 256 || sy <= (part < 2 ? -32 : -16) || sy >= 224) continue;
        u16 index = used_sprites++, *sat = sat_buffer + 4*index;
        sat[0] = 128+sy;
        sat[1] = (part < 2 ? 0x0700 : 0x0500) | (index+1);
        sat[2] = (dialogue_visible ? 0 : 0x8000) | (attr & 0x7800) |
                 (hud_base + scene_hud_tile_count + 16*phase + offsets[part]);
        sat[3] = 128+sx;
    }
}

static void draw_stage_actors(void)
{
    used_sprites = 0;
    if (!hide_player)
        draw_pose((u16)player.character*128 + player.frame,
                  stage1a_pixel_x(&player) - player.cameraX, player.y - player.cameraY, player.left);
    if (room1_actor) {
        static const u8 order[3] = {1, 0, 2};
        for (u16 j = 0; j < 3; ++j) {
            u16 i = order[j];
            u16 *actor = room1_actors + 3*i;
            u16 flags = actor[2] >> 8;
            if (room1_status[i] & 0x80)
                draw_pose(897 + (actor[2] & 255), (s16)room1_render[2*i] - player.cameraX,
                          (s16)room1_render[2*i+1] - player.cameraY,
                          (flags & 0x80) && !(flags & 4));
        }
    }
    for (u16 i = 0; i < 10; ++i) if (weapons[i].remaining) {
        static const s16 offset_y[3] = {0, -32, -16};
        for (u16 part = 0; part < 3 && used_sprites < 64; ++part) {
            s16 x = weapons[i].x - player.cameraX;
            s16 y = weapons[i].y - player.cameraY + offset_y[part];
            if (weapons[i].vx < 0) x -= 16;
            if (x <= -16 || x >= 256 || y <= -16 || y >= 224) continue;
            u16 index = used_sprites++, *sat = sat_buffer + 4*index;
            sat[0] = 128 + y;
            sat[1] = 0x0500 | (index + 1);
            sat[2] = (dialogue_visible ? 0x6000 : 0xe000) | (weapons[i].vx < 0 ? 0x0800 : 0) |
                     (scene_tile_count + 256 + part*4);
            sat[3] = 128 + x;
        }
    }
    if (hostile_active_count) for (u16 i = 0; i < 10; ++i) if (hostile_shots[i].active) {
        Stage1aHostileShot *shot = &hostile_shots[i];
        u8 tick = (shot->age - 1) & 7;
        u8 phase = tick < 3 ? 0 : (tick < 5 ? 1 : 2);
        draw_hostile_pose(phase, hostile_pixel_x(shot) - player.cameraX,
                          shot->y - player.cameraY, shot->vx > 0);
    }
    for (u16 i = 0; i < 10; ++i) {
        Stage1aActor *actor = &events.actor[i];
        if (actor->active) {
            draw_pose(512 + actor->frame_id, (s16)actor->x_px - player.cameraX,
                      (s16)actor->y_px - player.cameraY, actor->left);
            if (actor->death_timer) {
                u8 elapsed = 23 - actor->death_timer;
                u16 frame = elapsed < 3 ? 86 : elapsed < 8 ? 87 : elapsed < 13 ? 88 :
                            elapsed < 18 ? 89 : 90;
                const volatile u8 *piece = stage1a_poses + stage1a_pose_index[769 + frame];
                u8 count = *piece++;
                while (count-- && used_sprites < 64) {
                    s16 x = (s16)actor->x_px - player.cameraX + (s8)piece[0];
                    s16 y = (s16)actor->y_px - 12 - player.cameraY + (s8)piece[1];
                    u16 attr = ((u16)piece[2] << 8) | piece[3];
                    piece += 4;
                    if (x <= -16 || x >= 256 || y <= -16 || y >= 224) continue;
                    u16 pattern = attr & 0x7ff, cached = 0;
                    while (cached < effect_pattern_count && effect_patterns[cached] != pattern) ++cached;
                    if (cached == effect_pattern_count) continue;
                    u16 index = used_sprites++, *sat = sat_buffer + 4*index;
                    sat[0] = 128 + y;
                    sat[1] = 0x0500 | (index + 1);
                    sat[2] = (dialogue_visible ? 0 : 0x8000) | (attr & 0x7800) |
                             (scene_tile_count + 268 + 4*cached);
                    sat[3] = 128 + x;
                }
            }
        }
    }
    /* Keep props after mobile actors so their appearance cannot invalidate
     * every resident actor pattern slot and trigger excess VRAM transfers. */
    if (!room1_actor) for (u16 i = 0; i < events.prop_limit; ++i) {
        Stage1aProp *prop = &events.prop[i];
        if (!prop->active) continue;
        u8 kind = prop->value & 0x7f;
        if (kind >= 11) continue;
        if ((prop->value & 0x80) || prop->age < 180 || !(prop->age & 1)) {
            u16 frame = 0x6a + ((prop->value & 0x80) ? 0 : kind);
            draw_pose(1153 + frame, prop->x*16 + 8 - player.cameraX,
                      prop->y*16 + 8 - player.cameraY, FALSE);
        }
    }
    if (used_sprites) sat_buffer[(used_sprites - 1)*4 + 1] &= 0xff00;
    else { sat_buffer[0] = 0; sat_buffer[1] = 0; }
    DMA_doCPUCopy(DMA_VRAM, sat_buffer, SAT, used_sprites ? 4*used_sprites : 4, 2);
}

/* Retail $59DD consumes the countdown/frame pairs from the end. This
 * advances the initializer's sequence until its actor handler changes it. */
static void advance_actors(void)
{
    for (u16 i = 0; i < 10; ++i) {
        Stage1aActor *actor = &events.actor[i];
        u8 animation_reset = 0;
        if (!actor->active) continue;
        actor->hit_blocked = !!actor->hit_cooldown;
        if (actor->death_timer) {
            /* Retail $C7EE leaves the placement latch set after a kill. */
            if (!--actor->death_timer) {
                actor->active = 0;
                events.actors_scanned = 0;
            }
            continue;
        }
        if (actor->hit_cooldown) {
            u8 paused = actor->hit_cooldown > 1;
            --actor->hit_cooldown;
            if (paused) continue;
        }
        if (actor->handler_id == 2) {
            actor->left = stage1a_pixel_x(&player) < (s16)actor->x_px;
            if (!actor->timer) {
                if (actor->state < 2) {
                    for (s16 j = 9; j >= 0; --j) if (!hostile_shots[j].active) {
                        hostile_shots[j].x = ((s32)actor->x_px + (actor->left ? -24 : 24))*256;
                        hostile_shots[j].y = actor->y_px - 37;
                        hostile_shots[j].vx = actor->left ? -384 : 384;
                        hostile_shots[j].active = 1;
                        hostile_shots[j].age = 0;
                        ++hostile_active_count;
                        break;
                    }
                    ++actor->state;
                    actor->timer = 59;
                    actor->animation_id = 40;
                    const u8 *seq = stage1a_actor_sequences + stage1a_actor_sequence_index[40];
                    actor->remaining = seq[0];
                    actor->frame_id = seq[actor->remaining*2];
                    actor->countdown = seq[actor->remaining*2-1];
                    animation_reset = 1;
                } else {
                    actor->state = 0;
                    actor->timer = 179;
                }
            } else --actor->timer;
            if (!animation_reset && actor->animation_id == 40 &&
                actor->remaining == 1 && actor->countdown == 1) {
                actor->animation_id = 39;
                const u8 *seq = stage1a_actor_sequences + stage1a_actor_sequence_index[39];
                actor->remaining = seq[0];
                actor->frame_id = seq[actor->remaining*2];
                actor->countdown = seq[actor->remaining*2-1];
                animation_reset = 1;
            }
        } else if (actor->handler_id == 1) {
            if (!actor->just_spawned) {
                /* $5A44 tests the metatile beneath the actor before the
                 * handler integrates horizontal motion. */
                u8 ground = stage1a_cell_response(actor->x_px >> 4, actor->y_px >> 4);
                if (actor->vy >= 0 && (ground & 0x80) && actor->y_fraction < 8) {
                    actor->y_px &= ~15;
                    actor->y_fraction = actor->vy = 0;
                } else {
                    if (++actor->vy == 0) ++actor->vy;
                    if (actor->vy > 5) actor->vy = 5;
                    actor->y_fraction += actor->vy * 8;
                    while (actor->y_fraction < 0) { --actor->y_px; actor->y_fraction += 16; }
                    while (actor->y_fraction >= 16) { ++actor->y_px; actor->y_fraction -= 16; }
                }
                actor->x_px += actor->vx;
                if (!actor->vy && actor->animation_id == 37) {
                    actor->animation_id = 36;
                    const u8 *seq = stage1a_actor_sequences + stage1a_actor_sequence_index[36];
                    actor->remaining = seq[0];
                    actor->frame_id = seq[actor->remaining*2];
                    actor->countdown = seq[actor->remaining*2-1];
                    animation_reset = 1;
                }
            }
            if (actor->timer) --actor->timer;
            else if (!actor->vy) {
                s16 delta = stage1a_pixel_x(&player) - (s16)actor->x_px;
                actor->left = delta < 0;
                actor->vx = actor->left ? -1 : 1;
                if (!actor->state && delta >= -80 && delta < 80) {
                    actor->state = 1;
                    actor->vy = -16;
                    actor->vx *= 2;
                    actor->timer = 50;
                    actor->animation_id = 37;
                    const u8 *seq = stage1a_actor_sequences + stage1a_actor_sequence_index[37];
                    actor->remaining = seq[0];
                    actor->frame_id = seq[actor->remaining*2];
                    actor->countdown = seq[actor->remaining*2-1];
                    continue;
                }
            }
        }
        const u8 *seq = stage1a_actor_sequences + stage1a_actor_sequence_index[actor->animation_id];
        if (!animation_reset) stage1a_actor_animation_step(actor, seq);
        /* $5C19-$5C3B releases a slot and its placement latch when it
         * leaves the 64-pixel margin around the 256-pixel viewport. */
        s16 x = (s16)actor->x_px - player.cameraX;
        s16 y = (s16)actor->y_px - player.cameraY;
        if (x < -64 || x >= 320 || y < -64 || y >= 320)
            stage1a_release_actor(&events, i);
    }
}

/* $C23C/$C2E8/$C33F test the player and type-2 template boxes, then
 * $C728 applies the template's two damage points and knockback. */
static void collide_with_actors(void)
{
    if (player.invulnerability || player.hurt) return;
    for (s16 i = 9; i >= 0; --i) {
        Stage1aActor *actor = &events.actor[i];
        if (!actor->active || actor->death_timer || actor->hit_blocked || (actor->handler_id != 1 && actor->handler_id != 2)) continue;
        s16 dx = stage1a_pixel_x(&player) - (s16)actor->x_px;
        s16 dy = (player.y - 24) * 16 - ((s16)actor->y_px - (actor->handler_id == 2 ? 24 : 12)) * 16 - actor->y_fraction;
        if (dx < 0) dx = -dx;
        if (dy < 0) dy = -dy;
        if (dx > 15 || (dy >> 4) > (actor->handler_id == 2 ? 44 : 32)) continue;
        u8 damage = actor->handler_id == 2 ? 3 : 2;
        player.health = player.health > damage ? player.health - damage : 0;
        player.invulnerability = 90;
        player.hurt = 1;
        player.vx = player.left ? 16 : -16;
        return;
    }
}

static void advance_hostile_shots(void)
{
    if (!hostile_active_count) return;
    for (s16 i = 9; i >= 0; --i) {
        Stage1aHostileShot *shot = &hostile_shots[i];
        if (!shot->active) continue;
        shot->x += shot->vx;
        ++shot->age;
        s16 x = hostile_pixel_x(shot);
        if (x < player.cameraX - 16 || x >= player.cameraX + 272) {
            shot->active = 0;
            --hostile_active_count;
            continue;
        }
        if (!player.invulnerability && !player.hurt) {
            s16 dx = stage1a_pixel_x(&player) - x;
            s16 dy = player.y - 24 - shot->y;
            if (dx < 0) dx = -dx;
            if (dy < 0) dy = -dy;
            if (dx <= 15 && dy <= 34) {
                player.health = player.health > 2 ? player.health - 2 : 0;
                player.invulnerability = 90;
                player.hurt = 1;
                player.vx = player.left ? 16 : -16;
            }
        }
    }
}

/* Character 0's basic attack allocates a short-lived moving hitbox.
 * $C41C compares its centre and half-extents with actor collision boxes. */
static u8 weapon_intersects(const Stage1aWeapon *weapon, const Stage1aActor *actor)
{
    s16 dx = weapon->x - (s16)actor->x_px;
    s16 dy = (weapon->y - ((s16)actor->y_px - (actor->handler_id == 2 ? 24 : 12))) * 16 - actor->y_fraction;
    if (dx < 0) dx = -dx;
    if (dy < 0) dy = -dy;
    return dx <= 14 && (dy >> 4) <= (actor->handler_id == 2 ? 44 : 32);
}

/* $6992/$6A08: revealed props expire, then test the player's box. */
static void advance_pickups(void)
{
    for (u16 i = 0; i < events.prop_limit; ++i) {
        Stage1aProp *prop = &events.prop[i];
        if (!prop->active || (prop->value & 0x80)) continue;
        if (++prop->age >= 240) {
            prop->active = 0;
            events.props_scanned = 0;
            continue;
        }
        s16 dx = stage1a_pixel_x(&player) - ((s16)prop->x * 16 + 8);
        s16 dy = player.y - 16 - ((s16)prop->y * 16 + 8);
        if (dx < 0) dx = -dx;
        if (dy < 0) dy = -dy;
        if (dx <= 12 && dy <= 24 && prop->value == 7) {
            player.magic = player.magic < 22 ? player.magic + 2 : 24;
            prop->active = 0;
            events.props_scanned = 0;
        }
    }
}

static void advance_weapons(s16 old_x, s16 old_y)
{
    if (player.attackStarted && player.character == 0) {
        cd_sfx(0); /* $7C3C effect 0, retail character-0 basic attack */
        for (s16 i = 9; i >= 0; --i) if (!weapons[i].remaining) {
            weapons[i].x = old_x + (player.left ? -16 : 16);
            weapons[i].y = old_y - 20;
            weapons[i].vx = player.left ? -2 : 2;
            weapons[i].remaining = player.chargedShot ? 24 : 8;
            weapons[i].damage = player.chargedShot ? 3 : 2;
            break;
        }
    }
    /* $C4C6-$C4DC remembers the last overlapping projectile slot until it
     * leaves the actor's box, so one long-lived shot cannot hit repeatedly. */
    if (tracked_weapon_actors) {
        u8 still_tracked = 0;
        for (u16 j = 0; j < 10; ++j) {
            Stage1aActor *actor = &events.actor[j];
            if (!actor->active || actor->last_weapon >= 10) continue;
            if (!actor->hit_blocked && !actor->hit_cooldown) {
                Stage1aWeapon *last = &weapons[actor->last_weapon];
                if (!last->remaining || !weapon_intersects(last, actor)) actor->last_weapon = 255;
            }
            if (actor->last_weapon < 10) still_tracked = 1;
        }
        tracked_weapon_actors = still_tracked;
    }
    for (s16 i = 9; i >= 0; --i) {
        Stage1aWeapon *weapon = &weapons[i];
        if (!weapon->remaining) continue;
        weapon->x += weapon->vx;
        /* $6B1F opens the hidden prop when the shot overlaps its box. */
        for (u16 j = 0; j < events.prop_limit; ++j) {
            Stage1aProp *prop = &events.prop[j];
            if (!prop->active || !(prop->value & 0x80)) continue;
            s16 dx = weapon->x - ((s16)prop->x * 16 + 8);
            s16 dy = weapon->y - ((s16)prop->y * 16 + 8);
            if (dx < 0) dx = -dx;
            if (dy < 0) dy = -dy;
            if (dx <= 10 && dy <= 30) {
                prop->value &= 0x7f;
                prop->age = 0;
            }
        }
        for (s16 j = 9; j >= 0; --j) {
            Stage1aActor *actor = &events.actor[j];
            if (!actor->active || actor->death_timer || actor->hit_blocked || actor->hit_cooldown || (actor->handler_id != 1 && actor->handler_id != 2)) continue;
            if (actor->last_weapon != i && weapon_intersects(weapon, actor)) {
                actor->last_weapon = i;
                tracked_weapon_actors = 1;
                if (actor->health <= weapon->damage) {
                    actor->health = 0;
                    actor->death_timer = 23;
                } else {
                    actor->health -= weapon->damage;
                    actor->hit_cooldown = 10;
                }
            }
        }
        --weapon->remaining;
    }
}

static u8 source_pad(u8 buttons)
{
    u8 pad = 0;
    if (buttons & BUTTON_B) pad |= 1;
    if (buttons & BUTTON_C) pad |= 2;
    if (buttons & BUTTON_UP) pad |= 0x10;
    if (buttons & BUTTON_RIGHT) pad |= 0x20;
    if (buttons & BUTTON_DOWN) pad |= 0x40;
    if (buttons & BUTTON_LEFT) pad |= 0x80;
    return pad;
}

static void record_frame(u8 pad)
{
    frame_trace.input = pad;
    frame_trace.x_hi = player.x >> 16;
    frame_trace.x_lo = player.x;
    frame_trace.y = player.y;
    frame_trace.camera_x = player.cameraX;
    frame_trace.camera_y = player.cameraY;
    frame_trace.vx = player.vx;
    frame_trace.vy = player.vy;
    frame_trace.airborne = player.airborne;
    frame_trace.attack = player.attacking;
    frame_trace.animation = player.selector;
    frame_trace.pose = player.frame;
    frame_trace.ground = stage1a_cell_response(player.x >> 12, player.y >> 4);
    u16 count = 0, first = 0xffff;
    for (u16 i = 0; i < 10; ++i) if (events.actor[i].active) {
        ++count;
        if (events.actor[i].record_id < first) {
            first = events.actor[i].record_id;
            frame_trace.actor_x = events.actor[i].x_px;
            frame_trace.actor_y = events.actor[i].y_px;
            frame_trace.actor_pose = events.actor[i].frame_id;
            frame_trace.actor_animation = events.actor[i].animation_id;
            frame_trace.actor_health = events.actor[i].health;
            frame_trace.actor_dead = !!events.actor[i].death_timer;
        }
    }
    frame_trace.actors = count;
    frame_trace.first_record = first;
    frame_trace.health = player.health;
    frame_trace.invulnerability = player.invulnerability;
    frame_trace.hurt = player.hurt;
    frame_trace.seconds = remaining_seconds;
    frame_trace.clock_fraction = clock_fraction;
    frame_trace.charge = player.charge;
    frame_trace.weapon_remaining = 0;
    for (s16 i = 9; i >= 0; --i) if (weapons[i].remaining) {
        frame_trace.weapon_x = weapons[i].x;
        frame_trace.weapon_y = weapons[i].y;
        frame_trace.weapon_remaining = weapons[i].remaining;
        break;
    }
    if (room1_actor) {
        frame_trace.script_a_x = room1_actors[0];
        frame_trace.script_a_y = room1_actors[1];
        frame_trace.script_a_pose = room1_actors[2] & 255;
        frame_trace.script_a_flags = room1_actors[2] >> 8;
        frame_trace.script_b_x = room1_actors[3];
        frame_trace.script_b_y = room1_actors[4];
        frame_trace.script_b_pose = room1_actors[5] & 255;
        frame_trace.script_b_flags = room1_actors[5] >> 8;
    }
    frame_trace.hostile_count = hostile_active_count;
    frame_trace.magic = player.magic;
    frame_trace.prop0_value = events.prop[0].active ? events.prop[0].value : 0;
    frame_trace.prop0_record = events.prop[0].active ? events.prop[0].record_id : 0xffff;
    if (hostile_active_count) for (s16 i = 9; i >= 0; --i) if (hostile_shots[i].active) {
            frame_trace.hostile_x = hostile_pixel_x(&hostile_shots[i]);
            frame_trace.hostile_y = hostile_shots[i].y;
            break;
    }
    ++frame_trace.frame;
}

static void enter_room(u8 region, u8 character)
{
    const Stage1aRegion *room = &stage1a_regions[region];
    if (region != 1) room1_actor = 0;
    volatile u8 *event_bytes = (volatile u8 *)&events;
    for (u16 i = 0; i < sizeof(events); ++i) event_bytes[i] = 0;
    volatile u8 *weapon_bytes = (volatile u8 *)weapons;
    for (u16 i = 0; i < sizeof(weapons); ++i) weapon_bytes[i] = 0;
    tracked_weapon_actors = 0;
    volatile u8 *hostile_bytes = (volatile u8 *)hostile_shots;
    for (u16 i = 0; i < sizeof(hostile_shots); ++i) hostile_bytes[i] = 0;
    hostile_active_count = 0;
    stage1a_init(&player, room->start_x*16, room->start_y*16, character, FALSE);
    player.cameraX = player.cameraMinX = room->min_x*16;
    player.cameraY = player.cameraMinY = room->min_y*16;
    player.cameraMaxX = room->max_x*16;
    player.cameraMaxY = room->max_y*16;
    if (trace_room_load) record_frame(source_pad(cd_read_buttons()));
    DMA_doCPUCopy(DMA_CRAM, (void *)(stage1a_sprite_palettes + character*16), 96, 16, 2);
    if (world_preloaded) {
        world_preloaded = 0;
        apply_world_scroll();
    } else world_scroll(-1, -1);
    draw_stage_actors();
}

/* Source-controlled events between the room 1 dialogue and exit are
 * reproduced from an input-controlled retail execution. The timeline stops
 * on each captured dialogue page and resumes on the player's B press. */
static void play_room_script(const u16 *step, u8 *previous, u8 ready)
{
    u8 preload_rows = 0, restore_chunks = 0;
    while (step[0] != 0xffff) {
        if (!ready) cd_wait_frame();
        ready = 0;
        s16 old_x = player.cameraX, old_y = player.cameraY;
        player.x = (s32)step[1] * 256;
        player.y = step[2];
        player.selector = step[3];
        player.frame = step[4];
        player.cameraX = step[5];
        player.cameraY = step[6];
        player.left = !!(step[7] & 0x80);
        for (u16 i = 0; i < 9; ++i) room1_actors[i] = step[8+i];
        player.health = step[17];
        remaining_seconds = step[18];
        clock_fraction = step[19];
        player.charge = step[20];
        for (u16 i = 0; i < 6; ++i) room1_render[i] = step[21+i];
        for (u16 i = 0; i < 3; ++i) room1_status[i] = step[27+i];
        if (step[0] == 1) {
            if (!preload_rows) display(FALSE);
            if (preload_rows < 32) world_row(0, 64 + preload_rows++);
            else if (restore_chunks < 3 + effect_pattern_count) {
                u16 pattern, destination;
                if (restore_chunks < 3) {
                    const volatile u8 *piece = stage1a_poses + stage1a_pose_index[768] + 1 + 4*restore_chunks;
                    pattern = (((u16)piece[2] << 8) | piece[3]) & 0x7ff;
                    destination = scene_tile_count + 256 + 4*restore_chunks;
                } else {
                    pattern = effect_patterns[restore_chunks-3];
                    destination = scene_tile_count + 268 + 4*(restore_chunks-3);
                }
                DMA_doCPUCopy(DMA_VRAM, (void *)(stage1a_patterns + (u32)pattern*32),
                              destination*32, 64, 2);
                ++restore_chunks;
            }
            if (player.cameraX == 0 && player.cameraY == 512 && preload_rows == 32) {
                world_preloaded = 1;
                apply_world_scroll();
            } else world_scroll(old_x, old_y);
        } else world_scroll(old_x, old_y);
        if (step[0] != 1) draw_stage_actors();
        draw_hud();
        u8 held = cd_read_buttons();
        *previous = held;
        record_frame(source_pad(held));
        if (step[0] & 0x8000) {
            civilian_dialogue(step[0] & 255, TRUE);
            for (;;) {
                cd_wait_frame();
                held = cd_read_buttons();
                u8 pressed = held & ~*previous;
                *previous = held;
                if (pressed & BUTTON_B) break;
            }
            civilian_dialogue(0, FALSE);
            ready = 1;
        }
        step += 30;
    }
    if (fixed_cache) {
        fixed_cache = 0;
        for (u16 i = 0; i < 64; ++i) resident_pattern[i] = 0xffff;
    }
}

void main(void)
{
    frame_trace.signature[0] = 0x5631;
    frame_trace.signature[1] = 0x4154;
    setup_vdp();
    *(vu16 *)VDP_CTRL_PORT = 0x9001; /* 64x32 plane, H32 viewport */
    u16 blanks[64];
    for (u16 i = 0; i < 64; ++i) {
        blanks[i] = BLANK_TILE;
        resident_pattern[i] = 0xffff;
    }
    for (u16 i = 0; i < 32; ++i)
        DMA_doCPUCopy(DMA_VRAM, blanks, PLANE_B + i*128, 64, 2);
    const volatile u8 *shot = stage1a_poses + stage1a_pose_index[768] + 1;
    for (u16 i = 0; i < 3; ++i, shot += 4) {
        u16 pattern = (((u16)shot[2] << 8) | shot[3]) & 0x7ff;
        DMA_doCPUCopy(DMA_VRAM, (void *)(stage1a_patterns + (u32)pattern*32),
                      (scene_tile_count + 256 + i*4)*32, 64, 2);
    }
    for (u16 frame = 86; frame <= 90; ++frame) {
        const volatile u8 *piece = stage1a_poses + stage1a_pose_index[769 + frame];
        u8 count = *piece++;
        while (count--) {
            u16 pattern = (((u16)piece[2] << 8) | piece[3]) & 0x7ff;
            piece += 4;
            u16 index = 0;
            while (index < effect_pattern_count && effect_patterns[index] != pattern) ++index;
            if (index == effect_pattern_count && effect_pattern_count < 30) {
                effect_patterns[effect_pattern_count++] = pattern;
                DMA_doCPUCopy(DMA_VRAM, (void *)(stage1a_patterns + (u32)pattern*32),
                              (scene_tile_count + 268 + index*4)*32, 64, 2);
            }
        }
    }
    hud_base = scene_tile_count + 268 + effect_pattern_count*4;
    DMA_doCPUCopy(DMA_VRAM, (void *)stage1a_hud_tiles, hud_base*32, scene_hud_tile_count*16, 2);
    DMA_doCPUCopy(DMA_VRAM, (void *)stage1a_hostile_tiles,
                  (hud_base + scene_hud_tile_count)*32, 48*16, 2);
    for (u16 i = 0; i < stage1a_player_cache[0]; ++i) {
        u16 pattern = stage1a_player_cache[1+i];
        DMA_doCPUCopy(DMA_VRAM, (void *)(stage1a_patterns + (u32)pattern*32),
                      (hud_base + scene_hud_tile_count + 48 + 4*i)*32, 64, 2);
    }
    /* The captured opening dialogue ends on the civilian's first input. */
    u8 region = 0, message = 1, resume_pause = 0;
    u8 fall_ticks = 0, death_pause = 0, respawn = 0, lives = 2;
    remaining_seconds = 300;
    clock_fraction = 58;
    clock_delay = 11;
    enter_room(region, 3);
    player.charge = 1;
    draw_hud();
    civilian_dialogue(0, TRUE);
    display(TRUE);
    if (scene_audio) cd_audio(scene_audio);
    u8 previous = cd_read_buttons();
    for (;;) {
        cd_wait_frame();
        u8 held = cd_read_buttons(), pressed = held & ~previous;
        previous = held;
        if (pressed & BUTTON_B) {
            civilian_dialogue(0, FALSE);
            player.previous = 1;
            resume_pause = 11;
            break;
        }
        if ((pressed & BUTTON_START) && (held & BUTTON_A)) {
            civilian_dialogue(0, FALSE);
            display(FALSE);
            region = 3;
            remaining_seconds = 291;
            clock_fraction = clock_delay = 0;
            resume_pause = 0;
            enter_room(region, 0);
            draw_hud();
            display(TRUE);
            break;
        }
    }
    for (;;) {
        cd_wait_frame();
        u8 held = cd_read_buttons(), pad = source_pad(held), pressed = held & ~previous;
        if (pressed & BUTTON_START) {
            if (!(held & BUTTON_A)) break;
            region = 3;
            display(FALSE);
            remaining_seconds = 291;
            clock_fraction = clock_delay = 0;
            resume_pause = 0;
            enter_room(region, 0);
            draw_hud();
            display(TRUE);
            previous = held;
            continue;
        }
        previous = held;
        if (death_pause) {
            --death_pause;
            record_frame(pad);
            continue;
        }
        if (respawn == 1) {
            --lives;
            player.health = 24;
            player.magic = 0;
            remaining_seconds = 300;
            clock_fraction = 60;
            record_frame(pad);
            respawn = 2;
            continue;
        }
        if (respawn == 2) {
            display(FALSE);
            u8 cooldown = player.cooldown;
            trace_room_load = 1;
            enter_room(region, player.character);
            player.cooldown = cooldown;
            trace_room_load = 0;
            draw_hud();
            display(TRUE);
            fall_ticks = respawn = 0;
            clock_delay = resume_pause = 4;
            continue;
        }
        if (resume_pause) {
            --resume_pause;
            player.previous = pad;
            tick_clock();
            draw_hud();
            record_frame(pad);
            if (!resume_pause) hide_player = 0;
            continue;
        }
        s16 old_x = player.cameraX, old_y = player.cameraY;
        s16 old_player_x = stage1a_pixel_x(&player), old_player_y = player.y;
        u8 old_charge = player.charge;
        stage1a_step(&player, pad);
        if (clock_delay && !player.attackStarted) player.charge = old_charge;
        stage1a_events_step(&events, player.cameraX >> 4, player.cameraY >> 4, player.x >> 12);
        advance_actors();
        advance_pickups();
        advance_weapons(old_player_x, old_player_y);
        collide_with_actors();
        advance_hostile_shots();
        if (region < 2 && stage1a_exit_reached(region, player.x >> 12, player.y >> 4, 0)) {
            ++region;
            if (region == 1) {
                /* $792B requests the transition after this update. The
                 * original freezes its state while the room is loaded. */
                tick_clock();
                world_scroll(old_x, old_y);
                draw_stage_actors();
                draw_hud();
                record_frame(pad);
                display(FALSE);
                for (u16 i = 0; i < 60; ++i) cd_wait_frame();
                u8 health = player.health;
                room1_actor = 1;
                room1_actors[3] = 2168;
                room1_actors[4] = 208;
                room1_actors[5] = 0xd065;
                room1_render[2] = 2168;
                room1_render[3] = 208;
                room1_status[1] = 0x84;
                enter_room(region, player.character);
                player.health = health;
                draw_hud();
                display(TRUE);
                record_frame(pad);
                for (u8 page = 3; page < 8; ++page) {
                    civilian_dialogue(page, TRUE);
                    for (;;) {
                        cd_wait_frame();
                        held = cd_read_buttons();
                        pressed = held & ~previous;
                        previous = held;
                        if (pressed & BUTTON_B) break;
                    }
                }
                civilian_dialogue(3, FALSE);
                play_room_script(stage1a_room1_timeline, &previous, 0);
                region = 2;
                display(FALSE);
                u16 cached = 0;
                for (u16 i = 0; i < 65; ++i) {
                    cd_wait_frame();
                    if (i < 32) world_row(320, i);
                    for (u16 j = 0; j < 2 && cached < stage1a_room2_cache[0]; ++j) {
                        u16 pattern = stage1a_room2_cache[1+cached];
                        DMA_doCPUCopy(DMA_VRAM, (void *)(stage1a_patterns + (u32)pattern*32),
                                      (scene_tile_count + 4*cached)*32, 64, 2);
                        ++cached;
                    }
                }
                fixed_cache = 1;
                world_preloaded = 1;
                trace_room_load = 1;
                enter_room(region, player.character);
                trace_room_load = 0;
                room1_actor = 1;
                display(TRUE);
                play_room_script(stage1a_room2_timeline, &previous, 0);
                region = 3;
                hide_player = 1;
                display(FALSE);
                enter_room(region, 0);
                player.selector = 0x98;
                player.frame = 0x28;
                clock_delay = resume_pause = 10;
                display(TRUE);
                player.previous = source_pad(cd_read_buttons());
                continue;
            }
            display(FALSE);
            u8 health = player.health;
            enter_room(region, player.character);
            player.health = health;
            display(TRUE);
        }
        tick_clock();
        world_scroll(old_x, old_y);
        draw_stage_actors();
        draw_hud();
        record_frame(pad);
        /* $4D1A starts $237A when the foot leaves the screen; $4233
         * advances it and requests a life reload at $80. */
        if (fall_ticks) ++fall_ticks;
        else if (player.y - player.cameraY >= 256) fall_ticks = 2;
        if (fall_ticks == 128 && lives) {
            death_pause = 63;
            respawn = 1;
        }
        if (region == 0 && player.character == 3 && (pressed & BUTTON_C)) {
            cd_wait_frame();
            player.action = 0;
            player.selector = 0x98;
            player.frame = 0x28;
            player.remaining = 1;
            player.delay = 255;
            draw_stage_actors();
            record_frame(pad);
            civilian_dialogue(message, TRUE);
            message = 2;
            for (;;) {
                cd_wait_frame();
                held = cd_read_buttons();
                pressed = held & ~previous;
                previous = held;
                if (pressed & BUTTON_B) break;
            }
            civilian_dialogue(message, FALSE);
            player.previous = 1;
            clock_delay = resume_pause = 11;
        }
    }
    if (scene_audio) cd_audio(0);
    next_module = scene_next;
    display(FALSE);
}
