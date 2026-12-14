"""Check the local PCE character replays and the T22 Genesis Plus GX mix."""
from pathlib import Path

import numpy as np
from scipy.signal import correlate

from test_city_cdda import mono


def match(recording, sample, rate):
    index = int(correlate(recording, sample, mode="valid").argmax())
    score = float(np.corrcoef(recording[index:index+len(sample)], sample)[0,1])
    return index / rate, score


def hit(folder, character, frame):
    ram = np.fromfile(folder/"ram.raw", dtype=np.uint8).reshape(-1,8192)
    assert ram[frame,0x378] == character
    assert ram[frame,0x38d] < ram[frame-1,0x38d]
    pcm = np.fromfile(folder/"pcm.raw", dtype="<i2").reshape(-1,2).mean(axis=1)
    start = round(frame*48000/59.83)
    return pcm[start:start+14000]


def main():
    root = Path(__file__).resolve().parents[1]/"build/stg1a-rooftops-20261212"
    reference = hit(root/"sound21b",0,2234)[1400:4400]
    for char,(name,folder,frame) in enumerate([
        ("Yuko","hurt22a0",23), ("Cham","cham22wait",486), ("Valna","hurt22a2",348)
    ]):
        _, score = match(hit(root/folder,char,frame),reference,48000)
        print(name,frame,score)
        assert score > 0.98
    track = mono(root/"t22-build/a38.wav")
    output = mono(root/"music22/audio.wav")
    rate = 44100/8
    for seconds,expected in [(44,1.4),(75,32.4),(187,2.1)]:
        sample = output[round(seconds*rate):round((seconds+1)*rate)]
        offset,score = match(track,sample,rate)
        print(seconds,offset,score)
        assert score > 0.65 and abs(offset-expected)<0.1


if __name__ == "__main__":
    main()
