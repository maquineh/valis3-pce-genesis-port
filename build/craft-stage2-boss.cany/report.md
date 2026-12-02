# Investigation report

**Question:** Do the STG2C boss and fireball on Mega CD match their captured PCE sprite shapes, and can the normal boss encounter render them correctly?

**Purpose:** Continue the playable Stage 2 port from the existing captures.

**Done when:** Compare the source shapes with the emulator before and after a reproducible art fix; verify the boss still opens STAGE3A.

## What we looked at

- states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.mc3 (source pose and flame)
- build/craft-stage2-frames/before/frame_3000.png (previous STG2BOSS.MMD)
- build/craft-stage2-frames/boss-final/boss.png and fire.png (rebuilt STG2BOSS.MMD)
- dist/valis3_mcd.cue (playable disc)

## What we found

### In the baseline Genesis Plus GX intro capture (frame 3000), 1232 of the 1319 opaque pixels of the intended captured blue figure differ at tolerance 20. The rest of the 48x64 comparison was masked identically.

- **Confidence:** Worked it out (derived)
- **Evidence:**
  - `ev_d86cd50922e3b583b41e086d9ef847a3da3b4f2735708238d4a320edc896b2ae` — 1232 of 3072 pixel(s) differ (max channel delta 255).

### In the rebuilt STG2BOSS.MMD, all 1319 opaque boss pixels in the 48x64 pose and all 203 opaque pixels of a moving 16x16 flame match the supplied PCE capture at a tolerance of 20 per RGB channel. Transparent reference pixels were masked in both images.

- **Confidence:** Worked it out (derived)
- **Evidence:**
  - `ev_aef900981b84f3b4af11e73a949cf932418de4b075721513a18ca6906528ce50` — The two screenshots are identical within the threshold.
  - `ev_d790216e1baa2bbbeec0e46e8cd6b2019678d7adb9cb36694ba0f8e2f2db67ac` — The two screenshots are identical within the threshold.

### After the controller-driven fight, frame 6000 shows the ice castle again: 57060 of 57344 pixels are identical to the pre-change STAGE3A screen at the same frame. The separate emulator trace reports the 20-to-5 scene transition.

- **Confidence:** Worked it out (derived)
- **Evidence:**
  - `ev_fecb93bfeab3d2b71f52d967bf2536959bd698e7ad0d0687ca41b415776aa7f4` — 284 of 57344 pixel(s) differ (max channel delta 238).

## Open questions

- How do the original arena layout, movement and attack timing compare across a full retail encounter? The supplied .mc3 confirms only a pose and flame. _(severity Medium, Open)_
  - would settle it: Compare a multi-frame gameplay capture; the port still uses the corridor and its own 16-HP combat tuning.

## How this was done

- **Mode:** Clean room (nothing inside the original was read)
- **Engines:** builtin

## Handoff

Play dist/valis3_mcd.cue (one LEFT from CITY for the boss). The original 288x232 preview is build/craft-stage2-frames/states.mc3.png. The boss art comes from states/…mc3 SAT 2-5; the fire is SAT 6. The identically named root state supplies the corridor, not these actors. Regenerate with tools/pack_stage2_boss.py. Pixel captures and HP/transition output are in build/craft-stage2-frames/boss-final/ and boss-final.log; the normal route and disc checks are in route-default.log and verify-final.log. The color threshold of 20 is only for the emulator display ramp. To match the retail encounter further, compare the original outdoor arena and movement across frames; one pose does not establish behavior.

## Evidence ledger

- `ev_d86cd50922e3b583b41e086d9ef847a3da3b4f2735708238d4a320edc896b2ae` **web_pixels_compare** — 1232 of 3072 pixel(s) differ (max channel delta 255). (Worked it out)
- `ev_aef900981b84f3b4af11e73a949cf932418de4b075721513a18ca6906528ce50` **web_pixels_compare** — The two screenshots are identical within the threshold. (Worked it out)
- `ev_d790216e1baa2bbbeec0e46e8cd6b2019678d7adb9cb36694ba0f8e2f2db67ac` **web_pixels_compare** — The two screenshots are identical within the threshold. (Worked it out)
- `ev_fecb93bfeab3d2b71f52d967bf2536959bd698e7ad0d0687ca41b415776aa7f4` **web_pixels_compare** — 284 of 57344 pixel(s) differ (max channel delta 238). (Worked it out)

