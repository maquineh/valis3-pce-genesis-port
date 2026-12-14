#include <cstdio>
#include <cstdlib>

// End-of-frame reads only; gameplay, VDC registers, and timing are untouched.
static void CaptureSTG1AObservation()
{
 static unsigned frame = 0;
 const unsigned current = frame++;
 const char* path = std::getenv("STG1A_OBSERVATION");
 // The roof trace keeps RAM, SAT and CRAM every frame, plus VRAM every
 // eighth frame. Default captures keep the original fixed-width format.
 const bool rooftops = std::getenv("STG1A_ROOFTOPS") != nullptr;
 if(!path || (rooftops ? current < 1950 : (current < 600 || current > 2100)))
  return;
 static FILE* stream = std::fopen(path, "wb");
 if(!stream)
  std::abort();
 uint16 vram[32768], sat[256], palette[512];
 const bool with_vram = !rooftops || (current % 8 == 0);
 if(with_vram)
  for(unsigned n = 0; n < 32768; ++n) vram[n] = vce->PeekVDCVRAM(0, n);
 for(unsigned n = 0; n < 256; ++n) sat[n] = vce->PeekVDCSAT(0, n);
 for(unsigned n = 0; n < 512; ++n) palette[n] = vce->PeekPRAM(n);
 std::fwrite(&current, sizeof(current), 1, stream);
 if(with_vram) std::fwrite(vram, sizeof(vram), 1, stream);
 std::fwrite(sat, sizeof(sat), 1, stream);
 std::fwrite(palette, sizeof(palette), 1, stream);
 std::fwrite(BaseRAM, 8192, 1, stream);
 std::fflush(stream);
}
