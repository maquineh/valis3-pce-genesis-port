"""Coordinates in the PCE TJCD0009 disc (user data, relative to INDEX 01)."""
from pathlib import Path

from cue_split import parse_cue


class RomProvenance:
    STAGE_SECTORS = {  # Track 2 INDEX 01-relative sector, identified by the STG header.
        'STG1A': 304, 'STG2A': 344, 'STG2B': 384, 'STG2C': 424,
        'STG3A': 464, 'STG3B': 504, 'STG4A': 544, 'STG4B': 584,
        'STG4C': 624, 'STG5A': 664,
    }
    STAGE_BYTES = 40 * 2048
    PALETTE = 0x264  # @rom 0x000264 relative to the STG user-data block
    TILES = 0x6000   # @rom 0x006000 verified against STG2A VDC byte 0x2000
    WORLD_GRID = 0x2000       # @rom 0x002000 STG block user-data offset
    CELL_PROPERTIES = 0x2100  # @rom 0x002100 STG block user-data offset
    METATILES = 0x2200        # @rom 0x002200 STG block user-data offset
    FIRST_PAGE = 0x2A00       # @rom 0x002A00 STG block user-data offset
    FRAME_POINTERS = 0x07E4   # STG user bytes; $7952 splits the 8-bit frame ID
    ANIMATION_POINTERS = 0x0744  # $5A34, stage bank
    ACTOR_TEMPLATES = 0x009C     # $5765, 19 bytes per stage-local template
    SPRITE_PALETTES = 0x0464     # stage bytes; source VCE sprite palettes
    PLACEMENT_Y = 0x0924        # $564D..$56AC, parallel STG arrays
    PLACEMENT_X = 0x0980
    PLACEMENT_FLAGS = 0x09DC
    PLACEMENT_LATCH = 0x0A38
    SPAWN_SCAN = 0x55F4         # CPU address in the sector-32 engine overlay
    PLAYER_CONTROL = 0x47C9      # includes off-screen input guard at $47EB
    PLAYER_DASH_AIR_GATE = 0x486B  # airborne skips RUN; rejected dash falls through to II
    PLAYER_DASH_START = 0x495F     # full-charge gate, 32 updates, signed speed
    PLAYER_JUMP_SUSTAIN = 0x4982   # DOWN preserves timer; held I restores upward speed
    PLAYER_POSE_CONTROL = 0x4FC4  # standing/crouching/air attack selection
    PLAYER_ANIMATION_POINTERS = 0x04A8  # bank $84, CPU $A4A8
    PLAYER_FRAME_POINTERS = 0x04F6      # bank $84, CPU $A4F6
    STG2A_YUKO = 0xC000  # track 2 INDEX 01 user bytes, VDC sprite pattern 640
    PLAYER_ARMORED_GRAPHICS = 0x36000   # track-2 payload, native area-4 VRAM
    PLAYER_LEFT_CLAMP = 0x4D68   # fraction reset and X=16, sector-32 overlay
    WEAPON_VIEWPORT_CULL = 0x62EA  # signed Q4 X relative to camera, same overlay
    ACTOR_GRAVITY = 0x5A44       # terrain query $5AB6, sector-32 engine overlay
    ACTOR_RETIRE = 0x5C19        # retirement and latch release through $5C4E
    FALL_COUNTER = 0x4233        # sector-32 engine overlay, $237A to $80
    STAGE_SCRIPT = 0x6E9A        # STG1A scripted event dispatch
    ACTOR_HANDLER_SECTOR = 44    # MPR4 $82, mapped at $8000
    STG1A_HANDLER_1 = 0x8150     # CPU address in sector-44 dispatch bank
    STG1A_HANDLER_2 = 0x81B9
    FRAME_LOOKUP = 0x7952       # CPU address in the same overlay
    SAT_OVERLAY_SECTOR = 48     # MPR6 $83, mapped at $C000 with the stage
    FRAME_TO_SAT = 0xD4BE
    CPU_STAGE_BASE = 0xA000   # HuC6280 address in the loaded stage
    ENGINE_SECTOR = 32        # Track 2 INDEX 01-relative user sector
    ENGINE_BASE = 0x4000      # HuC6280 load address
    COLLISION_LOOKUP = 0x5F64 # @rom 0x005F64 HuC6280 CPU address
    ROW_LOOKUP = 0x5EED       # @rom 0x005EED HuC6280 CPU address
    STAGE_NAME_IN_CDRAM = 0xA000  # PCE CD RAM offset in gameplay captures
    PLAYER_VRAM_START = 0xA000  # Captured VDC VRAM byte, a different address space.
    PLAYER_BANK_BYTES = 0x4000
    PLAYER_TABLES_TRACK2 = 0x96000  # CDRAM bank $84, mapped at $A000 by $418A.
    SYNC = b'\x00' + b'\xff' * 10 + b'\x00'

    @classmethod
    def read_stage(cls, file_object, name, index01_sector=0):
        first = index01_sector + cls.STAGE_SECTORS[name]
        file_object.seek(first * 2352)
        block = bytearray()
        for sector in range(first, first + cls.STAGE_BYTES // 2048):
            raw = file_object.read(2352)
            if len(raw) != 2352 or raw[:12] != cls.SYNC or raw[15] != 1:
                raise ValueError(f'{name}: invalid Mode 1 frame at file sector {sector}')
            block.extend(raw[16:2064])
        if block[:6] != name.encode('ascii') + b'\0':
            raise ValueError(f'{name}: unexpected stage identifier {block[:6]!r}')
        return bytes(block)


def track2_source(root):
    """Locate track 2 in the original single-file cue or the INDEX 01 split."""
    cue = Path(root) / 'Valis_3_(NTSC-J)_[TJCD0009].cue'
    if cue.exists() and cue.with_suffix('.iso').is_file():
        track = next(t for t in parse_cue(cue) if t['number'] == 2)
        if track['type'] != 'MODE1/2352':
            raise ValueError('Expected a raw Mode 1 track 2')
        return cue.with_suffix('.iso'), track['index01']
    return Path(root) / 'build/extracted/data/track_02.bin', 0


def track2_payload(root):
    path, start = track2_source(root)
    if path.suffix.lower() == '.iso':
        toc = parse_cue(path.with_suffix('.cue'))
        stop = next(t['index01'] for t in toc if t['number'] == 3)
    else:
        stop = path.stat().st_size // 2352
    with path.open('rb') as disc:
        disc.seek(start * 2352)
        raw = disc.read((stop - start) * 2352)
    result = bytearray()
    for pos in range(0, (stop - start) * 2352, 2352):
        frame = raw[pos:pos+2352]
        if len(frame) != 2352 or frame[:12] != RomProvenance.SYNC or frame[15] != 1:
            raise ValueError(f'Invalid Mode 1 sector {pos//2352} of track 2')
        result.extend(frame[16:2064])
    return bytes(result)
