"""Pack Mednafen 1.32.1 -soundrecord replays, pce.cddavolume=0, PSG=100.
Pass orb39/psg.wav and descent2739/psg.wav (see checkpoint T39).
"""
import argparse
from pathlib import Path
import wave
import numpy as np
from scipy.signal import resample_poly


def clip(path, onset, size):
    with wave.open(str(path), 'rb') as wav:
        assert wav.getparams()[:3] == (2, 2, 48000)
        wav.setpos(onset - 96)
        data = np.frombuffer(wav.readframes((size - 2)*3), '<i2')
    mono = data.reshape(-1, 2).mean(axis=1)
    assert mono[:80].std() < 20 and mono[120:800].std() > 1000
    assert mono[-96:].std() < 100
    pcm = resample_poly(mono, 1, 3)
    pcm[-32:] *= np.linspace(1, 0, 32)
    values = np.rint(pcm * (126 / np.abs(pcm).max())).astype(np.int16)
    encoded = np.where(values >= 0, 128 + values, -values).astype('u1')
    assert len(encoded) == size - 2 and 255 not in encoded
    return encoded.tobytes() + bytes([128, 255])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('orb', type=Path)
    parser.add_argument('death', type=Path)
    args = parser.parse_args()
    # Frame 5046, HP 21 -> 19. Second explosion starts at frame 5548.
    data = clip(args.orb, 4049435, 1536) + clip(args.death, 4452199, 6656)
    (Path(__file__).resolve().parents[1]/'game/res/audio/boss1.pcm').write_bytes(data)
