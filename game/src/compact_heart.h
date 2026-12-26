/* Same 8x8 silhouette and tile slot as the PCE compact life marker.
 * Actor line 3 supplies white, cyan and blue without extra CRAM. */
static void load_compact_heart(u16 tile)
{
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(tile*32)|VRAM_W;
  vdp_data_32=0x00ff0ff0;
  vdp_data_32=0x0f66f66f;
  vdp_data_32=0xf66f666f;
  vdp_data_32=0xf666666f;
  vdp_data_32=0x0f1111f0;
  vdp_data_32=0x00f11f00;
  vdp_data_32=0x000ff000;
  vdp_data_32=0;
}
