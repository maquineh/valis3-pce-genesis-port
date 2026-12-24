#ifndef STAGE1A_EVENTS_H
#define STAGE1A_EVENTS_H

typedef struct {
    unsigned char record, x, y, flags, handler, sequence, frame, palette, duration;
} Stage1aPlacement;

typedef struct {
    unsigned char record, x, y, value;
} Stage1aPropPlacement;

typedef struct {
    unsigned char min_x, min_y, max_x, max_y, start_x, start_y, exit_x, exit_y;
} Stage1aRegion;

#include "stage1a_event_data.h"

/* $792B, entered with the stage script's $20 bit 3 clear. Region 4 has
   a separate entry path; $7940 wraps ordinary room indices modulo 4. */
static inline int stage1a_exit_reached(unsigned char region, unsigned char player_x,
                                      unsigned char player_y, unsigned char stage_flags)
{
    if (region >= 4 || (stage_flags & 8)) return 0;
    const Stage1aRegion *r = &stage1a_regions[region];
    return r->exit_y ? player_y == r->exit_y : player_x == r->exit_x;
}

typedef struct {
    unsigned char active, just_spawned, record_id, template_id;
    unsigned char handler_id, animation_id, frame_id, palette, countdown, remaining;
    signed char vx, vy;
    unsigned char state, timer, left, health, death_timer;
    volatile unsigned char hit_cooldown, hit_blocked, last_weapon;
    unsigned short x_px, y_px;
    short y_fraction;
} Stage1aActor;

/* $59DD advances each count/frame pair in reverse order. */
static inline void stage1a_actor_animation_step(Stage1aActor *actor, const unsigned char *seq)
{
    if (!actor->remaining) actor->remaining = seq[0];
    if (actor->countdown == 255) return;
    if (--actor->countdown) return;
    if (!--actor->remaining) actor->remaining = seq[0];
    actor->frame_id = seq[actor->remaining * 2];
    actor->countdown = seq[actor->remaining * 2 - 1];
}

typedef struct {
    unsigned char active, record_id, value, x, y, age;
} Stage1aProp;

typedef struct {
    Stage1aActor actor[10]; /* retail $56C7 allocates slots 9 down to 0 */
    Stage1aProp prop[8];    /* prop[0] corresponds to retail slot 4 */
    unsigned char placement_active[92];
    unsigned char opening_trigger, opening_triggered;
    unsigned char props_scanned, prop_camera_x, prop_camera_y, prop_limit;
    unsigned char actors_scanned, actor_camera_x, actor_camera_y;
} Stage1aEvents;

static inline int stage1a_clamp_cell(int cell)
{
    if (cell < 0) return 0;
    if (cell > 255) return 255;
    return cell;
}

/* The release path at $5C3B frees both the actor slot and its source latch. */
static inline void stage1a_release_actor(Stage1aEvents *events, unsigned short slot)
{
    Stage1aActor *actor = &events->actor[slot];
    if (actor->active) events->placement_active[actor->record_id] = 0;
    actor->active = 0;
    actor->just_spawned = 0;
    events->actors_scanned = 0;
}

/* $564B scans the perimeter. All regular STG1A records allow every edge. */
static inline void stage1a_scan_actors(Stage1aEvents *events, int camera_x, int camera_y)
{
    int i, slot;
    for (slot = 0; slot < 10; ++slot) events->actor[slot].just_spawned = 0;
    for (i = 0; i < (int)(sizeof(stage1a_placements) / sizeof(stage1a_placements[0])); ++i) {
        const Stage1aPlacement *p = &stage1a_placements[i];
        if (events->placement_active[p->record]) continue;
        if (p->x < stage1a_clamp_cell(camera_x - 3) || p->x >= stage1a_clamp_cell(camera_x + 19) ||
            p->y < camera_y || p->y >= stage1a_clamp_cell(camera_y + 18)) continue;
        if (p->x >= stage1a_clamp_cell(camera_x - 1) && p->x < stage1a_clamp_cell(camera_x + 17) &&
            p->y >= stage1a_clamp_cell(camera_y + 2) && p->y < stage1a_clamp_cell(camera_y + 16)) continue;
        for (slot = 9; slot >= 0 && events->actor[slot].active; --slot) {}
        if (slot < 0) break;
        Stage1aActor *a = &events->actor[slot];
        a->active = 1;
        a->just_spawned = 1;
        a->record_id = p->record;
        a->template_id = p->flags & 15;
        a->handler_id = p->handler;
        a->animation_id = p->sequence;
        a->frame_id = p->frame;
        a->palette = p->palette;
        a->countdown = p->duration;
        a->remaining = 0;
        a->vx = a->vy = 0;
        a->state = a->timer = a->left = 0;
        a->health = a->template_id == 2 ? 2 : (a->template_id == 3 ? 12 : 0);
        a->death_timer = 0;
        a->hit_cooldown = 0;
        a->hit_blocked = 0;
        a->last_weapon = 255;
        a->y_fraction = 0;
        a->x_px = p->x * 16 + 8;
        a->y_px = (p->y + 1) * 16;
        events->placement_active[p->record] = 1;
    }
}

/* $6933 allocates, then $69AC retires off-screen secondary objects. */
static inline void stage1a_scan_props(Stage1aEvents *events, int camera_x, int camera_y)
{
    int left = stage1a_clamp_cell(camera_x - 2);
    int right = stage1a_clamp_cell(camera_x + 18);
    int bottom = stage1a_clamp_cell(camera_y + 16);
    int i, slot;
    for (i = 0; i < (int)(sizeof(stage1a_prop_placements) / sizeof(stage1a_prop_placements[0])); ++i) {
        const Stage1aPropPlacement *p = &stage1a_prop_placements[i];
        if (events->placement_active[p->record] || p->x < left || p->x >= right ||
            p->y < camera_y || p->y >= bottom) continue;
        for (slot = 0; slot < 8 && events->prop[slot].active; ++slot) {}
        if (slot == 8) break;
        Stage1aProp *prop = &events->prop[slot];
        prop->active = 1;
        prop->record_id = p->record;
        prop->value = p->value ^ 0x80;
        prop->x = p->x;
        prop->y = p->y;
        prop->age = 0;
        if (events->prop_limit <= slot) events->prop_limit = slot + 1;
        events->placement_active[p->record] = 1;
    }
    for (slot = 0; slot < 8; ++slot) {
        Stage1aProp *prop = &events->prop[slot];
        if (prop->active && (prop->x < left || prop->x >= right ||
                             prop->y < camera_y || prop->y >= bottom)) {
            events->placement_active[prop->record_id] = 0;
            prop->active = 0;
        }
    }
    while (events->prop_limit && !events->prop[events->prop_limit - 1].active)
        --events->prop_limit;
}

/* Start with zeroed storage on entry into stage 1A, script state zero.
   All inputs are absolute 16-pixel metatile coordinates. */
static inline void stage1a_events_step(Stage1aEvents *events, unsigned char camera_x,
                                       unsigned char camera_y, unsigned char player_x)
{
    events->opening_trigger = !events->opening_triggered && player_x >= 15;
    if (events->opening_trigger) events->opening_triggered = 1;
    if (!events->actors_scanned || events->actor_camera_x != camera_x || events->actor_camera_y != camera_y) {
        stage1a_scan_actors(events, camera_x, camera_y);
        events->actors_scanned = 1;
        events->actor_camera_x = camera_x;
        events->actor_camera_y = camera_y;
    } else {
        for (unsigned short i = 0; i < 10; ++i) events->actor[i].just_spawned = 0;
    }
    /* Rescan when the camera cell changes or an interaction frees a slot. */
    if (!events->props_scanned || events->prop_camera_x != camera_x || events->prop_camera_y != camera_y) {
        stage1a_scan_props(events, camera_x, camera_y);
        events->props_scanned = 1;
        events->prop_camera_x = camera_x;
        events->prop_camera_y = camera_y;
    }
}

#endif
