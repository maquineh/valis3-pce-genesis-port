#include "campaign_items.h"

/* Between the packed room patterns (up to tile 647) and dialogue at 700. */
enum { CITY_ITEM_TILE = 672, CITY_ITEM_LINE = 1 };

/* Encounter placements authored for these rooms and their floor heights. */
static const struct {
  u16 x, y;
  u8 room, kind, boxed;
} city_items[] = {
  {112,166,ROOF,ITEM_POWER,1}, {164,168,ROOF,ITEM_HEAL,0},
  {318,152,ROOF,ITEM_RECOVER,0}, {380,152,ROOF,ITEM_SPEED,1},
  {426,152,ROOF,ITEM_POWER,1}, {514,136,ROOF,ITEM_1UP,0},
  {48,136,LATE,ITEM_FIRE,0}, {168,136,LATE,ITEM_SMALL_MP,0},
  {210,168,LATE,ITEM_POWER,1}, {332,152,LATE,ITEM_RECOVER,0},
  {422,136,LATE,ITEM_ICE,0}, {510,136,LATE,ITEM_LARGE_MP,0},
  {698,136,LATE,ITEM_SMALL_MP,0}, {808,152,LATE,ITEM_THUNDER,0},
  {930,168,LATE,ITEM_LARGE_MP,0}, {1080,168,LATE,ITEM_1UP,0}
};

enum { CITY_ITEM_COUNT = sizeof(city_items) / sizeof(city_items[0]) };
_Static_assert(CITY_ITEM_COUNT <= 16, "item flags use one u16");
static u16 taken_items, pickup_x, pickup_y;
static u8 item_ticks[CITY_ITEM_COUNT], item_kinds[CITY_ITEM_COUNT];
static u8 power_level, fast_charge, equipped_magic, mana, lives, pickup_flash;
static u8 displayed_mana, displayed_magic, displayed_lives;

static u8 sword_damage(s16 enemy_x, s16 enemy_feet);
static void draw_pose_parts(const s16 *pieces, u16 count, s16 x, s16 y, u8 flip);

static void reset_city_power(void)
{
  power_level = 1;
  fast_charge = mana = pickup_flash = 0;
  equipped_magic = ITEM_NO_MAGIC;
}

static void reset_city_items(void)
{
  taken_items = campaign_items.collected[FILE_STAGE1_MMD];
  hp = campaign_items.hp;
  lives = campaign_items.lives;
  mana = campaign_items.mana;
  power_level = campaign_items.power;
  fast_charge = campaign_items.speed;
  equipped_magic = campaign_items.magic;
  pickup_flash = 0;
  for (u8 i = 0; i < CITY_ITEM_COUNT; ++i) {
    item_ticks[i] = 0;
    item_kinds[i] = city_items[i].kind;
  }
}

static void save_city_items(void)
{
  campaign_items.hp = hp;
  campaign_items.lives = lives;
  campaign_items.mana = mana;
  campaign_items.power = power_level;
  campaign_items.speed = fast_charge;
  campaign_items.magic = equipped_magic;
  campaign_items.collected[FILE_STAGE1_MMD] = taken_items;
}

static void load_city_items(void)
{
  /* This bank is small enough to upload while the display is disabled. */
  vdp_ctrl_32 = to_vdp_addr(vram_addr_from_tileidx(CITY_ITEM_TILE)) | VRAM_W;
  for (u16 i = 0; i < ITEM_TILE_COUNT * 16; ++i)
    vdp_data_16 = city_item_bin[i];
}

static void show_pickup_flash(u16 x, u16 y)
{
  pickup_x = x;
  pickup_y = y;
  pickup_flash = 16;
}

static void collect_city_items(void)
{
  if (pickup_flash) --pickup_flash;
  for (u8 i = 0; i < CITY_ITEM_COUNT; ++i) {
    u16 flag = 1u << i;
    if (city_items[i].room != room || (taken_items & flag)) continue;
    u16 x = city_items[i].x, y = city_items[i].y;
    if (city_items[i].boxed) {
      if (!item_ticks[i]) {
        if (sword_damage(x, y + 16)) {
          item_ticks[i] = ITEM_DROP_TICKS;
          item_kinds[i] = item_box_contents(item_kinds[i], power_level);
          show_pickup_flash(x, y);
        }
        continue;
      }
      if (!--item_ticks[i]) {
        taken_items |= flag;
        continue;
      }
    }

    s16 dx = (s16)x - (s16)xpos, dy = (s16)y - (s16)feet;
    if (dx <= -14 || dx >= 14 || dy <= -45 || dy >= 0) continue;
    apply_pickup(item_kinds[i], &hp, &mana, &power_level, &fast_charge, &equipped_magic, &lives);
    taken_items |= flag;
    show_pickup_flash(x, y);
    engine_audio_command(CMD_PLAY_SFX, CITY_SFX_ITEM);
  }
}

static u16 city_item_attribute(u8 kind)
{
  return (CITY_ITEM_LINE << 13) | (CITY_ITEM_TILE + kind);
}

static void draw_city_icon(u8 kind, s16 screen_x, s16 y)
{
  s16 piece[] = {-4, -8, (s16)city_item_attribute(kind), 0};
  draw_pose_parts(piece, 1, screen_x, y, 0);
}

static void draw_city_items(void)
{
  for (u8 i = 0; i < CITY_ITEM_COUNT; ++i) {
    if (city_items[i].room != room || (taken_items & (1u << i))) continue;
    u8 kind = city_items[i].boxed && !item_ticks[i] ? ITEM_BOX : item_kinds[i];
    draw_city_icon(kind, city_items[i].x - camera, city_items[i].y);
  }
  if (pickup_flash)
    draw_city_icon(ITEM_SPARK, pickup_x - camera, pickup_y - (16 - pickup_flash));
}
