#ifndef STAGE1A_PLAYER_H
#define STAGE1A_PLAYER_H

/* TJCD0009 track 2, sector 32 at $4000. The caller supplies the stage's
 * $5F64 property response and the record selected by $50EF. */
static u8 stage1a_cell_response(u8 cellX, u8 cellY);
static const u8 *stage1a_sequence(u8 selector);

typedef struct {
    s32 x;                         /* world X in 8.8 pixels */
    s16 y;                         /* world Y of the foot, in pixels */
    s16 cameraX, cameraY;
    s16 cameraMinX, cameraMaxX, cameraMinY, cameraMaxY;
    s16 vx, vy;                    /* $24B9 speed index, $24A0 vertical counter */
    u8 character, left, airborne, jumping, crouched;
    volatile u8 lookingUp, attacking;
    u8 jumpTimer, cooldown, previous;
    u8 action, selector, remaining, frame, delay;
    u8 attackStarted;              /* rising II accepted on this update */
    u8 charge, chargedShot;
    volatile u8 health, hurt, invulnerability, magic, weapon_level;
} Stage1aPlayer;

static s16 stage1a_pixel_x(const Stage1aPlayer *p)
{
#ifdef __m68k__
    const volatile u8 *bytes = (const volatile u8 *)&p->x;
    return (s16)(((u16)bytes[1] << 8) | bytes[2]);
#else
    return (s16)(p->x >> 8);
#endif
}

/* $510F -> $5117 / $5131 / $5124 / $513E. The fourth selector set
 * takes the stage-bank branch in $50EF. */
static const u8 stage1a_action_selectors[4][12] = {
    {0,1,2,3,4,5,6,7,8,9,10,11},
    {24,25,26,27,28,29,30,31,32,33,34,35},
    {12,13,14,15,16,17,18,19,20,21,22,23},
    {0x98,0x99,0x9a,0x9b,0x9c,0x9d,0x98,0x98,0x98,0x98,0x98,0x98}
};

static u8 stage1a_action(Stage1aPlayer *p)
{
    /* $4FC4 dispatch order; jumping survives the last upward step. */
    if (p->hurt) return 10;
    if (p->attacking) return p->airborne ? 8 : (p->crouched ? 7 : 6);
    if (p->jumping) {
        if (p->vy >= 0) p->jumping = 0;
        return 2;
    }
    if (p->airborne) {
        if (p->action == 2 || p->vy >= 16 || p->action == 3) return 3;
        return p->action;
    }
    if (p->lookingUp) return 5;
    if (p->crouched) return 4;
    return p->vx ? 1 : 0;
}

static void stage1a_animate(Stage1aPlayer *p)
{
    /* $504E-$5071 holds the previous pose and its countdown while an
     * unjumped fall has not yet reached vertical speed $10. */
    if (!p->hurt && !p->attacking && !p->jumping && p->airborne && p->vy < 16 &&
        p->selector != stage1a_action_selectors[p->character][2]) return;
    u8 action = stage1a_action(p);
    u8 selector = stage1a_action_selectors[p->character][action];
    const u8 *seq = stage1a_sequence(selector);

    /* $5084-$50E9 consumes (delay,frame) pairs from the end. On a
     * ground/air attack transition it changes the frame but keeps the timer. */
    if (selector == p->selector) {
        if (p->delay == 255 || --p->delay) return;
        if (--p->remaining == 0) {
            if (action == 10) {
                p->hurt = 0;
                action = stage1a_action(p);
                selector = stage1a_action_selectors[p->character][action];
                seq = stage1a_sequence(selector);
            }
            else if (action >= 6 && action <= 8) {
                p->attacking = p->lookingUp = 0;
                action = stage1a_action(p);
                selector = stage1a_action_selectors[p->character][action];
                seq = stage1a_sequence(selector);
            }
            p->remaining = seq[0];
        }
    } else {
        p->selector = selector;
        if (action >= 6 && action <= 8 && p->action >= 6 && p->action <= 8) {
            p->action = action;
            p->frame = seq[2 * p->remaining];
            return;
        }
        p->remaining = seq[0];
    }
    p->action = action;
    p->selector = selector;
    p->frame = seq[2 * p->remaining];
    p->delay = seq[2 * p->remaining - 1];
}

static void stage1a_init(Stage1aPlayer *p, u16 worldX, u16 worldY, u8 character, u8 facingLeft)
{
    volatile u8 *bytes = (volatile u8 *)p;
    for (u16 i = 0; i < sizeof(*p); ++i) bytes[i] = 0;
    p->x = (s32)worldX * 256;
    p->y = (s16)worldY;
    p->character = character;
    p->health = 24;
    p->left = facingLeft;
    p->cameraMaxX = 0x200;        /* $23AC in the STG1A start area */
    p->selector = 255;
    stage1a_animate(p);
}

static u8 stage1a_wall(u8 col, u8 row, u8 skipHead, u8 lowerHalf)
{
    /* $4C73 tests all occupied rows at the proposed side. */
    u8 flags = stage1a_cell_response(col, row - 2) | stage1a_cell_response(col, row - 1);
    if (!skipHead) flags |= stage1a_cell_response(col, row - 3);
    if (lowerHalf) flags |= stage1a_cell_response(col, row);
    return flags & 0x40;
}

static void stage1a_step(Stage1aPlayer *p, u8 held)
{
    static const s16 speeds[] = {16,32,64,128,256,384,512}; /* $4E7D, 8.8 */
    u8 pressed = held & ~p->previous;
    u8 col = (u8)(p->x >> 12), row = (u8)((u16)p->y >> 4);
    u8 fineX = (u8)((p->x >> 8) & 15), fineY = (u8)(p->y & 15);
    u8 feet = stage1a_cell_response(col, row);
    s16 screenX, screenY, scroll;
    p->previous = held;
    p->attackStarted = 0;
    if (p->charge < 43) ++p->charge;
    p->lookingUp = p->crouched = 0;

    /* $4B63-$4C11. STG1A's static map contains responses $00 and $C0. */
    if (fineX < 5 && col) feet |= stage1a_cell_response(col - 1, row) & 0xd2;
    if (fineX >= 12 && col != 255) feet |= stage1a_cell_response(col + 1, row) & 0xd2;
    p->airborne = !(feet & 0xc0) || fineY >= 8;
    if (!p->airborne && p->vy > 0) {
        p->y -= fineY;
        fineY = 0;
        p->vy = 0;
    } else if (p->airborne || p->vy < 0) {
        if (++p->vy == 0) ++p->vy;
        if (p->vy > 99) p->vy = 99;
    }
    if (stage1a_cell_response(col, row - 3) & 0x40) p->crouched = 1;

    /* $47EB suppresses control once the foot is 256 pixels below the
     * camera; integration still runs as the character falls off-screen. */
    u8 controlEnabled = p->y - p->cameraY < 256;
    /* $4813-$49E3, directional priority left/right/down/up. */
    if (controlEnabled && !p->hurt && (held & 0xa0)) {
        p->left = !!(held & 0x80);
        if (p->airborne || !(p->attacking || p->crouched)) {
            /* $48BA/$48CA branch on unsigned ADC carry before clipping.
             * Reversing a speed magnitude greater than four immediately
             * takes the opposite speed limit. */
            if (p->left) {
                p->vx = p->vx >= 4 || p->vx <= -16 ? -20 : p->vx - 4;
            } else {
                p->vx = p->vx < -4 || p->vx >= 16 ? 20 : p->vx + 4;
            }
        } else {
            p->vx += (p->vx < 0) - (p->vx > 0);
        }
    } else if (controlEnabled && !p->hurt) {
        p->vx += (p->vx < 0) - (p->vx > 0);
        if (!p->airborne && (held & 0x40)) p->crouched = 1;
        else if (!p->crouched && !p->airborne && (held & 0x10)) p->lookingUp = 1;
    }
    if (controlEnabled && !p->hurt && !(held & 1)) p->jumpTimer = 0;
    else if (controlEnabled && !p->hurt && !(held & 0x40) && !p->crouched) {
        if ((pressed & 1) && !p->airborne) {
            p->jumping = 1;
            p->jumpTimer = (held & 0xb0) == 0x10 ? 24 : 18;
            p->vy = -5;
        } else if (!(pressed & 1) && p->jumpTimer) {
            --p->jumpTimer;
            p->vy = -5;
        }
    }
    if (p->invulnerability) --p->invulnerability;
    if (controlEnabled && p->cooldown) --p->cooldown;
    else if (controlEnabled && !p->hurt && p->character < 3 && (pressed & 2) && !p->attacking) {
        p->attacking = p->attackStarted = 1;
        p->chargedShot = p->charge >= 43;
        p->charge = 0;
        p->cooldown = 10;
    }

    /* $4C12 head contact, $4CE8 signed halving and $4C41 side contact. */
    if (fineY >= 8 && (stage1a_cell_response(col, row - 3) & 0x40)) {
        p->y += 16 - fineY;
        p->vy = p->jumpTimer = 0;
    }
    p->y += (p->vy >= 10 ? 5 : (p->vy >= 0 ? p->vy / 2 : -((1 - p->vy) / 2)));
    /* The game keeps the old cell/fine-Y for walls until $4F16, except
     * when $4C12 has snapped the foot and recomputed $254F/$2536. */
    if (fineY >= 8 && !p->vy && (stage1a_cell_response(col, row - 3) & 0x40)) {
        ++row;
        fineY = 0;
    }
    if (p->x >= 8 * 256 + 256 && stage1a_wall((u8)((p->x / 256 - 9) >> 4), row, p->crouched, fineY >= 8)) {
        p->x = ((s32)col * 16 + 8) * 256 + (p->x & 255);
        if (p->vx < 0) p->vx = 0;
    }
    if (stage1a_wall((u8)((p->x / 256 + 8) >> 4), row, p->crouched, fineY >= 8)) {
        p->x = ((s32)col * 16 + 8) * 256 + (p->x & 255);
        if (p->vx >= 0) p->vx = 0;
    }
    if (p->vx > 0) p->x += speeds[p->vx >> 2];
    if (p->vx < 0) p->x -= speeds[(-p->vx) >> 2];
    if (p->x < ((s32)p->cameraX + 16) * 256) p->x = ((s32)p->cameraX + 16) * 256;
    if (p->x >= ((s32)p->cameraX + 240) * 256) p->x = ((s32)p->cameraX + 240) * 256 + 255;

    /* $4D92-$4E40 follows the foot within the current room's bounds. */
    screenX = stage1a_pixel_x(p) - p->cameraX;
    screenY = p->y - p->cameraY;
    scroll = screenX < 112 ? screenX - 112 : (screenX >= 144 ? screenX - 143 : 0);
    p->cameraX += scroll;
    if (p->cameraX < p->cameraMinX) p->cameraX = p->cameraMinX;
    if (p->cameraX > p->cameraMaxX) p->cameraX = p->cameraMaxX;
    scroll = screenY < 160 ? screenY - 160 : (screenY >= 208 ? screenY - 207 : 0);
    p->cameraY += scroll;
    if (p->cameraY < p->cameraMinY) p->cameraY = p->cameraMinY;
    if (p->cameraY > p->cameraMaxY) p->cameraY = p->cameraMaxY;
    stage1a_animate(p);
}

#endif
