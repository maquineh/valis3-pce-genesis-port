using System;
using System.IO;
using System.Runtime.InteropServices;

class Disc {
 const string Core="genesis_plus_gx_libretro.dll";
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] [return: MarshalAs(UnmanagedType.I1)]
 delegate bool Env(uint c,IntPtr d);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void Video(IntPtr d,uint w,uint h,UIntPtr p);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void Poll();
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate short Input(uint port,uint dev,uint idx,uint id);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate UIntPtr Batch(IntPtr p,UIntPtr n);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void Audio(short l,short r);
 [StructLayout(LayoutKind.Sequential)] struct Game { public IntPtr path, data; public UIntPtr size; public IntPtr meta; }
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_set_environment(Env cb);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_set_video_refresh(Video cb);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_set_audio_sample_batch(Batch cb);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_set_audio_sample(Audio cb);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_set_input_poll(Poll cb);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_set_input_state(Input cb);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_init();
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] [return:MarshalAs(UnmanagedType.I1)] static extern bool retro_load_game(ref Game g);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_set_controller_port_device(uint p,uint d);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_run();
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_unload_game();
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern void retro_deinit();

 static int format,frame; static string outName; static bool moving;
 static IntPtr workDir=Marshal.StringToHGlobalAnsi(Environment.CurrentDirectory);
 static Env env=(c,d)=>{
   if(c==9 || c==31 || c==30){Marshal.WriteIntPtr(d,workDir); return true;}
   if(c==10){format=Marshal.ReadInt32(d); return format>=0 && format<=2;}
   if(c==3){Marshal.WriteByte(d,0);return true;}
   if(c==51) return true;
   return false;
 };
 static Video video=(d,w,h,p)=>{
   if(d==IntPtr.Zero || frame!=4786 && frame!=4854 && frame!=4882 && frame!=4970) return;
   int pitch=(int)p.ToUInt32(); var row=new byte[pitch];
   using(var f=File.Create(outName+frame+".ppm")){
     var header=System.Text.Encoding.ASCII.GetBytes("P6\n"+w+" "+h+"\n255\n");
     f.Write(header,0,header.Length);
     for(int y=0;y<h;y++){Marshal.Copy(IntPtr.Add(d,y*pitch),row,0,pitch);
       for(int x=0;x<w;x++){int v=0,r=0,g=0,b=0;
         if(format==1){v=BitConverter.ToInt32(row,4*x);r=v>>16;g=v>>8;b=v;}
         else{v=BitConverter.ToUInt16(row,2*x);int n=format==2?6:5;r=((v>>(5+n))&31)*255/31;g=((v>>5)&((1<<n)-1))*255/((1<<n)-1);b=(v&31)*255/31;}
         f.WriteByte((byte)r);f.WriteByte((byte)g);f.WriteByte((byte)b);
       }
     }
   }
 };
 static Poll poll=()=>{};
 static FileStream pcm;
 static Batch batch=(p,n)=>{if(frame>=900 && frame<1080 && p!=IntPtr.Zero){int len=(int)n.ToUInt32()*4;byte[] buf=new byte[len];Marshal.Copy(p,buf,0,len);pcm.Write(buf,0,len);}return n;};
 static Audio audio=(l,r)=>{};
 static int held(){ if(frame>4753){ int g=frame-4753; return 128 | ((g-1)%16<3?256:0); } if(frame>4553){ int g=frame-4553; return 128 | (((g>=85 && g<103)||(g>=180 && g<198)||(g>=260 && g<278)||(g>=340 && g<358))?1:0); } if(frame>4253){ int f=frame-4253; return (f>=11?128:0) | (f>=17 && (f-17)%16<3?1:0) | (f>=25 && (f-25)%16<3?256:0); } if ((frame>=900 && frame<903)||(frame>=916 && frame<919)||(frame>=932 && frame<935)||(frame>=948 && frame<951)||(frame>=964 && frame<967)||(frame>=980 && frame<983)||(frame>=996 && frame<999)) return 1; if(frame==1802 || frame==1884 || frame==1966 || frame==2048 || frame==2130 || frame==2308 || frame==2497 || frame==2579 || frame==2703 || frame==2861 || frame==3854) return 1; if(frame>=1027 && frame<1722) return 128; return (frame>=300 && frame<306)||(frame>=660 && frame<666)?8:0; }
 static Input input=(p,d,i,id)=>(short)(p!=0 || d!=1?0:(id==256?held():id<16?(held()>>(int)id)&1:0));
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern IntPtr retro_get_memory_data(uint id);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern UIntPtr retro_get_memory_size(uint id);
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] static extern UIntPtr retro_serialize_size();
 [DllImport(Core,CallingConvention=CallingConvention.Cdecl)] [return:MarshalAs(UnmanagedType.I1)] static extern bool retro_serialize(IntPtr data, UIntPtr length);
 static void DumpRam(){
  var size=(int)retro_get_memory_size(2).ToUInt32();var ptr=retro_get_memory_data(2);
  if(size>0 && ptr!=IntPtr.Zero){var ram=new byte[size];Marshal.Copy(ptr,ram,0,size);File.WriteAllBytes(outName+frame+".ram",ram);}
 }
 static int Main(string[] args){
  outName=args[1]; moving=args.Length>2; pcm=File.Create(outName+".pcm");
  retro_set_environment(env);retro_set_video_refresh(video);retro_set_audio_sample_batch(batch);retro_set_audio_sample(audio);
  retro_set_input_poll(poll);retro_set_input_state(input);retro_init();
  var game=new Game();game.path=Marshal.StringToHGlobalAnsi(Path.GetFullPath(args[0]));
  if(!retro_load_game(ref game)){Console.WriteLine("load failed"); return 1;}
  retro_set_controller_port_device(0,1);
  for(frame=0;frame<=4993;frame++){retro_run(); if(frame>=900) DumpRam();}
  pcm.Close();retro_unload_game();retro_deinit();
  Console.WriteLine("Captured "+outName+" pixel format "+format);return 0;
 }
}
