"""Local pointer bridge for Genesis Plus GX, paired with stage1a_magic.h."""
import ctypes as ct


def pointer_word(pos, size):
    """Map a window click back to H40 pixels, excluding letterboxing."""
    dw, dh = size
    scale = min(dw / 320, dh / 224)
    width, height = int(320 * scale), int(224 * scale)
    x = pos[0] - (dw - width) // 2
    y = pos[1] - (dh - height) // 2
    if not (0 <= x < width and 0 <= y < height):
        return 0
    return ((x * 160 // width) << 8) | (y * 224 // height)


class RoofPointer:
    def __init__(self, symbols):
        entries = [line.split() for line in symbols.read_text().splitlines()]
        address, = [int(row[0], 16) for row in entries
                    if len(row) == 3 and row[1] == 'b' and row[2] == 'roof_pointer']
        if not 0xff0000 <= address <= 0xfffffe or address & 1:
            raise ValueError('Invalid pointer mailbox address')
        self.offset = address & 65535

    def click(self, core, pos, size):
        ram = core.retro_get_memory_data(2)
        word = pointer_word(pos, size)
        # Other disc modules reuse the same work RAM. Only send a screen
        # position while STG1A owns the block. The game resolves the hit.
        if ram and word and ct.c_uint8.from_address(ram + 0xf501).value == 11:
            ct.c_uint16.from_address(ram + self.offset).value = word
