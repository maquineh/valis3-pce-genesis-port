"""Pack two clips from disc track 19 for the Mega CD voice channel."""
from pathlib import Path
import sys
import wave
import numpy as np
from scipy.signal import resample_poly, sosfilt, butter

def clip(track, start, end, divider):
    with wave.open(str(track),'rb') as w:
        assert (w.getframerate(),w.getsampwidth(),w.getnchannels()) == (44100,2,2)
        w.setpos(round(start*44100))
        stereo=np.frombuffer(w.readframes(round((end-start)*44100)),dtype='<i2').reshape(-1,2)
    # The speaking voice is centered. Filter bass, resample and use a small
    # fade at either cut to keep the PCM channel silent outside the dialogue.
    mid=stereo.astype(np.float64).mean(axis=1)
    voice=resample_poly(sosfilt(butter(2,100,fs=44100,btype='highpass',output='sos'),mid),1,divider)
    ramp=np.linspace(0,1,140)
    voice[:len(ramp)]*=ramp
    voice[-len(ramp):]*=ramp[::-1]
    values=np.rint(voice*123/np.max(np.abs(voice))).astype(np.int16)
    encoded=np.where(values>=0,0x80+values,-values).astype(np.uint8)
    # At the end the chip loops on a silent sample. 0xff is reserved.
    assert 0xff not in encoded
    return encoded.tobytes()+bytes((0x80,0xff))

def extract(track, dest):
    # Keep the legacy CITY request at 8820 Hz. Its silence loop and the
    # second start address are fixed by the 256-byte PCM page boundary.
    request=clip(track,7.98,11.60,5)
    # A startled intake of breath from the rescue scene. The original
    # abduction on the Japanese disc has only the written scream.
    reaction=clip(track,52.36,52.94,4)
    assert len(request)<=32000 and 32000+len(reaction)<=39913
    dest.write_bytes(request[:-2].ljust(31999,b'\x80')+b'\xff'+reaction)

if __name__=='__main__':
    extract(Path(sys.argv[1]),Path(sys.argv[2]))
