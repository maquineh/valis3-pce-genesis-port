"""Build the Mega CD voice bank from the Japanese disc's a19.wav and a68.wav."""
from pathlib import Path
import sys
import wave

import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

RATE = 44100
SCREAM_START = 32000


def mono(track, start, end):
    with wave.open(str(track), 'rb') as w:
        assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (RATE, 2, 2)
        w.setpos(round(start * RATE))
        data = w.readframes(round((end - start) * RATE))
    return np.frombuffer(data, dtype='<i2').reshape(-1, 2).mean(axis=1)


def cry(source):
    """Shape Cham's isolated consonant and open vowel into a single 'kyaa'.

    The capture has no separate voice on the JP disc. Use pitch-synchronous
    overlap-add on her other line, keeping the attack and the vowel separate
    so the cry never repeats a word or carries any background music.
    """
    time = np.arange(round(1.06 * RATE)) / RATE
    knots = np.array([0, .04, .08, .12, .18, .25, .37, .49, .57, .66, .76,
                      .83, .91, 1.01, 1.10, 1.18, 1.25]) * .85
    axis = np.arange(len(source))

    def stretch(positions, source_hz, notes):
        # Follow peaks in the recording at its original pitch. Place the
        # windowed pulses at the desired pitch, with a little natural jitter.
        rng = np.random.default_rng(173)
        out = np.zeros_like(time)
        peak = round(positions[0] * RATE)
        cursor = 160.
        while cursor < len(out) - 220:
            t = cursor / RATE
            hz = np.interp(t, knots, notes)
            hz *= 1 + .019*np.sin(41*t) + .011*np.sin(68*t) + rng.normal(0, .024)
            original = np.interp(t, knots, source_hz)
            period = RATE / original
            target = RATE * np.interp(t, knots, positions)
            while peak < target - .48 * period:
                lo = round(peak + .74 * period)
                peak = lo + np.argmax(source[lo:lo + round(.5 * period)])
            radius = round(.73 * period)
            i = np.arange(-radius, radius + 1)
            pulse = np.interp(peak + i * (.89 + .11 * hz/original), axis, source)
            out[round(cursor) + i] += np.hanning(len(pulse)) * pulse
            cursor += RATE / hz
        return out

    onset = stretch(
        [.603, .630, .646, .660, .673, .687, .692, .698, .71, .714, .721,
         .727, .741, .753, .769, .804, .900],
        [340, 340, 360, 370, 372, 379, 384, 389, 385, 385, 385, 385, 380, 356, 340, 330, 280],
        [380, 443, 539, 679, 751, 721, 701, 658, 695, 668, 691, 659, 614, 556, 506, 469, 392])
    vowel = stretch(
        [2.122, 2.140, 2.145, 2.150, 2.154, 2.158, 2.162, 2.166, 2.170,
         2.174, 2.178, 2.182, 2.186, 2.190, 2.204, 2.222, 2.242],
        [400, 400, 410, 408, 402, 390, 388, 380, 375, 375, 375, 375, 371, 370, 368, 364, 345],
        [440, 460, 536, 631, 688, 726, 699, 681, 657, 652, 614, 620, 590, 551, 516, 447, 394])
    mix = np.interp(time, [0, .12, .23, .67, .80, .94], [1, .62, .09, .14, .19, .45])
    voice = onset * mix + vowel * (1 - mix)
    voice *= np.interp(time, [0, .05, .145, .27, .4, .51, .595, .67, .765, .90, 1, 1.06],
                       [0, .7, .9, 1, .9, .87, .91, .88, .78, .48, .21, 0])
    # A short room tail and aperiodic breath soften the periodic vowel.
    for delay, gain in ((.033, .08), (.043, .08), (.062, .12), (.092, .15), (.153, .1)):
        n = round(RATE * delay)
        voice[n:] += voice[:-n] * gain
    noise = np.random.default_rng(45).normal(size=len(time))
    air = sosfilt(butter(2, 1400, fs=RATE, btype='highpass', output='sos'), noise)
    return voice + air * np.interp(time, [0, .04, .09, .35, .7, .8, .93, 1.05],
                                   [0, 2300, 1200, 940, 1230, 2130, 1130, 0])


def encode(samples, divider):
    highpass = butter(2, 100, fs=RATE, btype='highpass', output='sos')
    voice = resample_poly(sosfilt(highpass, samples), 1, divider)
    ramp = np.linspace(0, 1, 140)
    voice[:len(ramp)] *= ramp
    voice[-len(ramp):] *= ramp[::-1]
    values = np.rint(voice * 123 / np.max(np.abs(voice))).astype(np.int16)
    encoded = np.where(values >= 0, 0x80 + values, -values).astype(np.uint8)
    # At the end the chip loops on a silent sample. 0xff is reserved.
    assert 0xff not in encoded
    return encoded.tobytes() + bytes((0x80, 0xff))


def extract(track, dest, speech=None):
    # Preserve the exact legacy CITY request, its loop and the page boundary.
    request = encode(mono(track, 7.98, 11.60), 5)
    speech = speech or track.with_name(track.name.replace('19', '68'))
    if speech == track:
        raise ValueError('Specify the path to track 68 as the third argument')
    scream = encode(cry(mono(speech, 0, 2.3)), 6)
    assert len(request) <= SCREAM_START and SCREAM_START + len(scream) <= 39913
    dest.write_bytes(request[:-2].ljust(SCREAM_START - 1, b'\x80') + b'\xff' + scream)


if __name__ == '__main__':
    extract(*(Path(arg) for arg in sys.argv[1:]))
