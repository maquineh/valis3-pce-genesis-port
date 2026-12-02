"""Replay a Mednafen gameplay state against the retail CUE with Beetle PCE."""
import argparse
import ctypes as C
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import wave

from pce_state import decompress, parse_sections
from rom_provenance import RomProvenance


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATE = next((ROOT / "states").glob("*.stg1a.mc1"))
BUTTONS = {"idle": 0, "I": 0x100, "II": 1, "up": 0x10, "down": 0x20,
           "left": 0x40, "right": 0x80, "run": 8, "select": 4}


def digest(data):
    return sha256(data).hexdigest()


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p),
                ("size", C.c_size_t), ("meta", C.c_char_p)]


class Core:
    def __init__(self, core, bios_dir, cue, cdda_volume=None):
        lib = self.lib = C.CDLL(str(core.resolve()))
        self.callbacks = []
        self.mask = 0
        self.polls = 0
        self.video = None
        self.audio = bytearray()
        system = C.c_char_p(bytes(bios_dir.resolve()))
        self.cdda_value = C.create_string_buffer(str(cdda_volume).encode()) if cdda_volume is not None else None
        # The CD reader calls the frontend logger during TOC discovery.
        # Only its two fixed arguments are needed by this quiet frontend.
        logger = C.CFUNCTYPE(None, C.c_int, C.c_char_p)(lambda level, fmt: None)

        def callback(name, result, argtypes, fn):
            cb = C.CFUNCTYPE(result, *argtypes)(fn)
            self.callbacks.append(cb)
            getattr(lib, "retro_set_" + name)(cb)

        def environment(cmd, data):
            if cmd == 27:  # RETRO_ENVIRONMENT_GET_LOG_INTERFACE
                C.cast(data, C.POINTER(C.c_void_p))[0] = C.cast(logger, C.c_void_p)
            elif cmd == 9:  # RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY
                C.cast(data, C.POINTER(C.c_char_p))[0] = system
            elif cmd == 3:  # GET_CAN_DUPE
                C.cast(data, C.POINTER(C.c_bool))[0] = False
            elif cmd == 10:  # SET_PIXEL_FORMAT
                self.pixel_format = C.cast(data, C.POINTER(C.c_int))[0]
                return self.pixel_format in (0, 1, 2)
            elif cmd == 15 and self.cdda_value is not None:  # GET_VARIABLE
                item = C.cast(data, C.POINTER(C.c_void_p))
                key = C.string_at(item[0]).decode('ascii')
                if key != 'pce_cddavolume':
                    return False
                item[1] = C.cast(self.cdda_value, C.c_void_p).value
            elif cmd != 0x10033:  # GET_INPUT_BITMASKS
                return False
            return True

        def video(data, width, height, pitch):
            if data:
                stride = width * (4 if self.pixel_format == 1 else 2)
                pixels = b"".join(C.string_at(data + row*pitch, stride) for row in range(height))
                self.video = (width, height, pixels)

        def audio(data, count):
            self.audio.extend(C.string_at(data, count * 4))
            return count

        def input_state(port, device, index, button):
            if (port, device, index) != (0, 1, 0):
                return 0
            self.polls += 1
            return self.mask if button == 256 else (self.mask >> button & 1)

        self.pixel_format = 0
        callback("environment", C.c_bool, (C.c_uint, C.c_void_p), environment)
        callback("video_refresh", None, (C.c_void_p, C.c_uint, C.c_uint, C.c_size_t), video)
        callback("audio_sample", None, (C.c_int16, C.c_int16),
                 lambda left, right: self.audio.extend(struct.pack("<hh", left, right)))
        callback("audio_sample_batch", C.c_size_t, (C.c_void_p, C.c_size_t), audio)
        callback("input_poll", None, (), lambda: None)
        callback("input_state", C.c_int16, (C.c_uint,) * 4, input_state)
        lib.retro_serialize_size.restype = C.c_size_t
        for name in ("retro_serialize", "retro_unserialize"):
            fn = getattr(lib, name)
            fn.restype = C.c_bool
            fn.argtypes = [C.c_void_p, C.c_size_t]
        lib.retro_init()
        lib.retro_load_game.restype = C.c_bool
        if not lib.retro_load_game(C.byref(GameInfo(bytes(cue.resolve()), None, 0, None))):
            raise RuntimeError("The core rejected the retail CUE or BIOS directory")
        lib.retro_set_controller_port_device(0, 1)

    def load_state(self, raw):
        # This core reads sections directly after its 32-byte header, whereas
        # standalone Mednafen can place an RGB preview between those two.
        width, height = struct.unpack_from("<II", raw, 24)
        packed = bytearray(raw[:32] + raw[32 + width*height*3:])
        struct.pack_into("<III", packed, 20, len(packed), 0, 0)
        # Standalone Mednafen 1.32 names its pad sections INP0..4.
        # Beetle uses JOY0..4 for the same four fields and byte sizes.
        pos = 32
        while pos < len(packed):
            tag = packed[pos:pos+32].rstrip(b"\0")
            if len(tag) == 4 and tag[:3] == b"INP" and tag[3] in b"01234":
                packed[pos:pos+3] = b"JOY"
            pos += 36 + struct.unpack_from("<I", packed, pos+32)[0]
        if not self.lib.retro_unserialize(bytes(packed), len(packed)):
            raise ValueError("The core rejected the supplied state")

    def state(self):
        size = self.lib.retro_serialize_size()
        buf = C.create_string_buffer(size)
        if not size or not self.lib.retro_serialize(buf, size):
            raise RuntimeError("Could not serialize the emulated machine")
        return buf.raw[:struct.unpack_from("<I", buf, 20)[0]]

    def close(self):
        self.lib.retro_unload_game()
        self.lib.retro_deinit()


def identity(sections):
    # Explicitly verify that the imported executable, work memory and VDC
    # agree before treating any continued frame as gameplay evidence.
    return {f"{s}.{k}": digest(sections[s][k][2]) for s, k in (
        ("MAIN", "BaseRAM"), ("HuC", "CDRAM"), ("HuC", "SysCardRAM"),
        ("VDC", "VRAM"), ("VDC", "SAT"), ("VCE", "color_table"),
        ("CPU", "PC"), ("CPU", "MPR"))}


def mask_changes(script):
    changes = {}
    for item in script.split(","):
        frame, buttons = item.split("=")
        frame = int(frame)
        if frame <= 0 or frame in changes:
            raise ValueError("Controller changes need distinct, positive frame numbers")
        mask = 0
        for button in buttons.split("+"):
            mask |= BUTTONS[button]
        changes[frame] = mask
    return changes


def ppm(video, pixel_format):
    width, height, pixels = video
    if pixel_format == 1:  # XRGB8888 native-endian
        order = (2, 1, 0) if sys.byteorder == "little" else (1, 2, 3)
        rgb = bytearray(width * height * 3)
        for channel, source in enumerate(order):
            rgb[channel::3] = pixels[source::4]
    else:
        rgb = bytearray()
        green_bits = 6 if pixel_format == 2 else 5
        green_mask = (1 << green_bits) - 1
        for value, in struct.iter_unpack("=H", pixels):
            rgb.extend(((value >> (green_bits + 5) & 31) * 255 // 31,
                        (value >> 5 & green_mask) * 255 // green_mask,
                        (value & 31) * 255 // 31))
    return f"P6\n{width} {height}\n255\n".encode() + rgb


def capture(args):
    changes = mask_changes(args.input)
    if args.frames < max(changes):
        raise ValueError("Input change after final frame")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    raw = decompress(args.state)
    sections = parse_sections(raw)
    original = identity(sections)
    core = Core(args.core, args.bios_dir, args.cue, args.cdda_volume)
    try:
        core.load_state(raw)
        loaded = identity(parse_sections(core.state()))
        if original != loaded:
            raise ValueError(f"State import differs in {[k for k in original if original[k] != loaded[k]]}")
        report = {"state_file": args.state.name, "source_state_sha256": digest(raw),
                  "cue_sha256": digest(args.cue.read_bytes()),
                  "core_sha256": digest(args.core.read_bytes()),
                  "bios_sha256": digest((args.bios_dir / "syscard3.pce").read_bytes()),
                  "input": args.input, "cdda_volume": args.cdda_volume,
                  "imported": original, "frames": []}
        save = set(args.save)
        audio_pcm = bytearray()
        with (out / "base-ram.bin").open("wb") as base, (out / "sat.bin").open("wb") as sat_file:
            for i in range(args.frames + 1):
                if i:
                    core.mask = changes.get(i, core.mask)
                    core.polls = 0
                    core.audio.clear()
                    core.video = None
                    core.lib.retro_run()
                    if args.audio:
                        audio_pcm.extend(core.audio)
                state = core.state()
                fields = parse_sections(state)
                ram = fields["MAIN"]["BaseRAM"][2]
                sat = fields["VDC"]["SAT"][2]
                stage = fields["HuC"]["CDRAM"][2][RomProvenance.STAGE_NAME_IN_CDRAM:][:5]
                frame = {"frame": i, "mask": core.mask, "stage": stage.decode("ascii"),
                         "ram_sha256": digest(ram), "sat_sha256": digest(sat),
                         "controller_reads": core.polls,
                         "scroll": [int.from_bytes(fields["VDC"][k][2], "little") for k in ("BXR", "BYR")]}
                if i:
                    if not core.video or not core.polls:
                        raise ValueError(f"Missing controller or video callback on frame {i}")
                    width, height, pixels = core.video
                    frame.update(width=width, height=height, pixel_format=core.pixel_format,
                                 video_sha256=digest(pixels), audio_sha256=digest(core.audio),
                                 audio_samples=len(core.audio)//4)
                if i in save or i == args.frames:
                    (out / f"frame-{i:04d}.state.gz").write_bytes(gzip.compress(state, mtime=0))
                    if core.video:
                        (out / f"frame-{i:04d}.ppm").write_bytes(ppm(core.video, core.pixel_format))
                    frame["state_sha256"] = digest(state)
                base.write(ram)
                sat_file.write(sat)
                report["frames"].append(frame)
        (out / "trace.json").write_text(json.dumps(report, indent=2) + "\n")
        if args.audio:
            with wave.open(str(out / 'audio.wav'), 'wb') as audio_file:
                audio_file.setnchannels(2)
                audio_file.setsampwidth(2)
                audio_file.setframerate(44100)
                audio_file.writeframes(audio_pcm)
        print(f"{out}: {args.frames} frames, {stage!r}, {len(ram)} base RAM and {len(sat)} SAT bytes/frame")
    finally:
        core.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=ROOT / "build/extracted/beetle-pce-libretro/mednafen_pce_libretro.so")
    parser.add_argument("--bios-dir", type=Path, default=ROOT)
    parser.add_argument("--cue", type=Path, default=ROOT / "build/retail/Valis III (Japan).cue")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--input", default="1=idle", help="One-based frame=held buttons, e.g. 1=right,30=right+I,36=idle")
    parser.add_argument("--frames", type=int, default=120)
    parser.add_argument("--save", type=int, nargs="*", default=[])
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument('--cdda-volume', type=int, choices=range(101),
                        help='PCE core CDDA volume percentage for isolating other audio')
    parser.add_argument('--audio', action='store_true', help='save the source stereo callback as audio.wav')
    capture(parser.parse_args())
