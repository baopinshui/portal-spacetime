"""Run the application's actual full geodesic shader on saved physical camera events."""
import pathlib,sys,json,time,subprocess,ctypes as C
import numpy as np
from PIL import Image
HERE=pathlib.Path(__file__).resolve().parent
# Reuse the verified native renderer's initialization, texture and uniform paths.
source=(HERE/'render_native.py').read_text(encoding='utf8')
source=source[:source.index("start=time.perf_counter();print('Drawing'")]
source=source.replace("uniform('uResolution','uniform2fv',[[W,H]]);texid=", "W,H=(640,360) if '--preview' in sys.argv and '--full-size' not in sys.argv else (W,H);uniform('uResolution','uniform2fv',[[W,H]]);texid=")
exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())
frames=json.loads((CAP/'frames.json').read_text(encoding='utf8'))
ffmpeg=next(pathlib.Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
output=pathlib.Path(sys.argv[1]);output.parent.mkdir(parents=True,exist_ok=True)
preview='--preview' in sys.argv
indices=[0,120,300,599] if preview else range(len(frames))
selected=next((x[9:] for x in sys.argv if x.startswith('--frames=')),None)
if selected is not None:indices=[int(x) for x in selected.split(',')]
pixels=np.empty((H,W,4),np.uint8)
texture_handles={}
def update_texture(t):
 a=np.fromfile(CAP/t['file'],dtype=np.int32 if t['integer'] else np.float32)
 key=(t['unit'],t['width'],t['height'],t['components'],t['integer'])
 if key not in texture_handles:
  texture_handles[key]=upload(t['unit'],a,t['components'],t['integer'],t['width'],t['height'])
 else:
  active(33984+t['unit']);bind(3553,texture_handles[key]);F('glTexSubImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,0,0,t['width'],t['height'],36249 if t['integer'] else 6403 if t['components']==1 else 6408,5124 if t['integer'] else 5126,a.ctypes.data)
encoder=None
if not preview:
 encoder=subprocess.Popen([str(ffmpeg),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','60','-i','pipe:0','-an','-c:v','libvpx-vp9','-crf','16','-b:v','0','-deadline','good','-cpu-used','5','-row-mt','1','-threads','4',str(output)],stdin=subprocess.PIPE)
start=time.perf_counter();durations=[];statusAudit=[]
try:
 for i in indices:
  if i>=len(frames):continue
  frame=frames[i];tic=time.perf_counter()
  for t in frame['textures']:update_texture(t)
  for name,u in frame['uniforms'].items():uniform(name,u['kind'],u['args'])
  if '--opaque' in sys.argv:uniform('uSolidCut','uniform4fv',[[0,0,1,1]])
  if '--exact' in sys.argv:uniform('uSolidLODPatches','uniform1i',[0])
  uniform('uResolution','uniform2fv',[[W,H]])
  # Tiled submissions bound GPU command duration without changing any rays.
  F('glEnable',None,[C.c_uint])(3089)
  for y in range(0,H,64):
   for x in range(0,W,128):
    F('glScissor',None,[C.c_int]*4)(x,y,min(128,W-x),min(64,H-y));draw(4,0,3)
  F('glDisable',None,[C.c_uint])(3089)
  F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
  assert error()==0
  rgb=np.ascontiguousarray(pixels[::-1,:,:3]);durations.append(time.perf_counter()-tic)
  if preview or i in [0,120,300,599]:Image.fromarray(rgb).save(output.with_name(output.stem+f'-{i:04}.png'))
  if '--audit-status' in sys.argv:
   uniform('uDebug','uniform1i',[5])
   F('glEnable',None,[C.c_uint])(3089)
   for y in range(0,H,64):
    for x in range(0,W,128):
     F('glScissor',None,[C.c_int]*4)(x,y,min(128,W-x),min(64,H-y));draw(4,0,3)
   F('glDisable',None,[C.c_uint])(3089)
   F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
   assert error()==0
   values,counts=np.unique(pixels[:,:,0],return_counts=True)
   statusAudit.append({'frame':i,'counts':dict(zip(map(int,values),map(int,counts)))})
   if np.any(values!=0):print('STATUS',statusAudit[-1],flush=True)
  if encoder:encoder.stdin.write(rgb.tobytes())
  if preview or i%30==0:print('FRAME',i,'seconds',round(time.perf_counter()-start,2),'draw',round(durations[-1],3),flush=True)
finally:
 if encoder:
  encoder.stdin.close();assert encoder.wait()==0
output.with_suffix('.render.json').write_text(json.dumps({'frames':len(durations),'seconds':time.perf_counter()-start,'drawSeconds':durations,'resolution':[W,H],'fps':60,'preview':preview,'statusAudit':statusAudit,'backend':'native OpenGL; application GLSL and physical camera integration'},indent=2),encoding='utf8')
