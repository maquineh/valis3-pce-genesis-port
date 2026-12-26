param([ValidateSet("NTSC","PAL")]$video,$rev='t271',$testSource='')
$ErrorActionPreference='Stop'
$b="build/stg1a-rooftops-20261212"
$o="$b/$rev-$video"
if(Test-Path $o){throw "Existing build $o"}
New-Item -ItemType Directory -Force $o | Out-Null
$region='US';$img='valis-t223'
if($video -eq 'pal'){$region='EU';$img+='pal'}
$id=docker create $img sh -c "touch src/stage2boss_state.c src/castle.c src/road.c src/city_items_res.s src/gallery.c src/stage4a_capture.c src/castle0.s src/castle1.s src/castle2.s src/gallery_res.s src/keep0.s src/keep1.s src/keep2.s src/lake_res.s src/phase4b2.s src/phase4c0.s src/phase4c1.s src/phase4c2.s src/road_res.s src/stage1a_state_res.s src/stage2b_state_res.s src/tower_res.s src/spx.c src/game.c src/stage2b_state.c src/stage2b_state_res.s src/lake_res.s src/stage2a2_state_res.s src/stage2_state_res.s src/city.c src/stage1a_state.c src/stage2_state.c src/stage2a2_state.c && make all REGION=$region VIDEO=$video"
$files=@('src/city_items_res.s','res/gfx/stage1a_roof_spells.bin','src/stage2_wave.h','res/gfx/stage1a_roof_tiles.bin','src/boss_flash.h','src/md_boss_colors.h','src/stage1a_roof.h','src/gallery.c','src/stage4a_capture.c','src/iceboss.h','src/campaign_items.h','src/scene_save_format.h','src/scene_save.h','src/spx.c','src/game.c','res/gfx/forest_gauge.bin','res/gfx/forest_yuko.bin','res/gfx/lake.bin','res/gfx/stage2_state_actors.bin','src/stage2b_state.c','src/stage2b_state_res.s','src/lake_res.s','src/forest_actors.h','src/streamed_corridor.h','res/gfx/forest.bin','res/gfx/stage2b_state_maps.bin','res/gfx/stage2b_state_tiles.bin','makefile','src/stage1a_init.s','src/stage2_vertical.h','src/stage2_wall.h','src/stage2_motion.h','src/stage2_contact_data.h','src/stage2_wall_data.h','src/stage2_hurt.h','res/gfx/stage2_hurt.bin','src/stage2a2_state_res.s','src/stage2_state_res.s','src/stage2a2_state.c','src/stage_pickups.h','src/stage1a_magic.h','src/city.c','src/coast_full.h','src/coast_meeting.h','src/stage2_state.c','src/stage1a_state.c','src/stage1a_combat.h','src/stage_combat.h','src/stage2_wave.h','src/stage2_boxes.h','src/coast_ascent.h','src/coast_storm.h','res/gfx/coast_full.bin','res/gfx/coast_meeting.bin')
$files+=@('src/castle0.s','src/castle1.s','src/castle2.s','src/gallery_res.s','src/keep0.s','src/keep1.s','src/keep2.s','src/lake_res.s','src/phase4c0.s','src/phase4c1.s','src/phase4c2.s','src/road_res.s','src/stage1a_state_res.s','src/stage2b_state_res.s','src/tower_res.s')
$files+="src/hud_ink.h"
$files+="res/gfx/hud_ink.bin"
$files+=@('src/castle.c','src/road.c','src/compact_heart.h','src/stage1a_room2_native_assets.h','res/gfx/script_meeting.bin','res/gfx/script_descent.bin','res/gfx/script_windows.bin','res/gfx/script_clock.bin')
$files+=@('src/stage2boss_state.c','src/sandguard.h','src/glames.h','res/gfx/glames.bin','res/gfx/iceboss.bin','res/gfx/phase4b2.bin','src/phase4b2.s')
$files+="src/stage4b3_capture.c"
$files+="src/cemetery.h" 
$folder="$o/input"
foreach($file in $files){
 New-Item -ItemType Directory -Force (Split-Path "$folder/$file") | Out-Null
 Copy-Item "game/$file" "$folder/$file"
}
if($testSource){foreach($name in "stage4a_capture.c","cemetery.h"){Copy-Item -LiteralPath "$testSource/$name" -Destination "$folder/src/$name"}}
docker cp "$folder/." "${id}:/work/game/"
if($LASTEXITCODE){throw 'copy'}
docker start -a $id *> "$o/build.log"
Get-Content "$o/build.log" -Tail 4
if($LASTEXITCODE){throw 'build'}
docker cp "${id}:/work/game/valis3.iso" "$o/valis3.iso"
docker cp "${id}:/work/game/build/." "$o/build"
python -B build/t271/cue.py $rev $video
if($LASTEXITCODE){throw 'cue'}
docker rm $id


