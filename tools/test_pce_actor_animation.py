"""Compare the native initial actor sequences with the retail $59DD updater."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

from pce_stage_events import placements
from test_pce_stage_events import Machine
from rom_provenance import track2_payload


class ActorAnimationTest(unittest.TestCase):
    def test_initial_sequences_against_retail(self):
        cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
        if not cc:
            self.skipTest("A C compiler is required")
        disc = track2_payload(Path("."))
        machine = Machine(disc, "STG1A")
        entries = {p["sequence"]: p for p in placements(machine.stage)[0]}
        for sequence, placement in entries.items():
            with self.subTest(sequence=sequence):
                at = placement["animation_offset"]
                source = machine.stage[at:at + 1 + machine.stage[at] * 2]
                code = r"""
#include <stdio.h>
#include "stage1a_events.h"
int main(void) {
    static const unsigned char sequence[] = { %s };
    Stage1aActor actor = {0};
    actor.remaining = sequence[0];
    actor.countdown = sequence[2 * actor.remaining - 1];
    actor.frame_id = sequence[2 * actor.remaining];
    for (int i = 0; i < 200; ++i) {
        stage1a_actor_animation_step(&actor, sequence);
        printf("%%u %%u %%u\n", actor.remaining, actor.countdown, actor.frame_id);
    }
}
""" % ", ".join(map(str, source))
                with tempfile.TemporaryDirectory() as temp:
                    cfile = Path(temp) / "check.c"
                    exe = Path(temp) / ("check.exe" if os.name == "nt" else "check")
                    cfile.write_text(code)
                    subprocess.run([cc, "-std=c99", "-Igame/src", str(cfile), "-o", str(exe)], check=True)
                    lines = subprocess.check_output([str(exe)], text=True).splitlines()
                ram = machine.mem
                machine.cpu.x = 0
                ram[0x243d] = sequence
                ram[0x240b] = sequence
                ram[0x23d9] = 0
                machine.run(0x5a18)
                for line in lines:
                    machine.run(0x59dd)
                    self.assertEqual(tuple(map(int, line.split())),
                                     (ram[0x2456], ram[0x2488], ram[0x246f]))


if __name__ == "__main__":
    unittest.main()
