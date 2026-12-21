"""Re-render all six views, verify a staged replacement, then replace old videos."""
import pathlib,subprocess,sys,time,json,hashlib,shutil,os
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parent
OUT=ROOT/'视频输出/中心扫过三组';STAGE=OUT/'_rerender_3_9_7'
STAGE.mkdir(exist_ok=False)
start=time.perf_counter();timings={}
shader=HERE/'shaders/solid.frag';digest=hashlib.sha256(shader.read_bytes()).hexdigest()
for case in ['rel','soft','hard']:
 for view in ['entry','exit']:
  name=f'{case}_{view}';shutil.copy2(OUT/f'{name}.scene.json',STAGE/f'{name}.scene.json')
  tick=time.perf_counter();print('BEGIN',name,flush=True)
  subprocess.run([sys.executable,str(HERE/'render_movie.py'),str(STAGE/f'{name}.webm'),f'--capture=video-{case}-{view}'],check=True)
  timings[name]=time.perf_counter()-tick;print('FINISHED',name,round(timings[name],1),'seconds',flush=True)
assert hashlib.sha256(shader.read_bytes()).hexdigest()==digest,'Shader changed during rendering'
subprocess.run([sys.executable,str(HERE/'assemble_center_videos.py'),f'--output-dir={STAGE}'],check=True)
subprocess.run([sys.executable,str(HERE/'audit_center_videos.py'),f'--output-dir={STAGE}'],check=True)
ff=next(pathlib.Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
final='中心扫过_三组对照_30s.mp4'
subprocess.run([str(ff),'-v','error','-xerror','-i',str(STAGE/final),'-f','null','-'],check=True)
(STAGE/'重新渲染记录.json').write_text(json.dumps({'version':'3.9.7','shaderSHA256':digest,'renderSeconds':timings,'totalSeconds':time.perf_counter()-start,'resolution':[1920,1080],'fps':60,'frames':1800,'durationSeconds':30,'physicalColor':'Stress/strain colors bypass relativistic color and intensity transforms; ordinary textures retain them.','fullDecodePassed':True},ensure_ascii=False,indent=2),encoding='utf8')
# Replace only named generated files in this verified workspace directory.
assert OUT.resolve()==(ROOT/'视频输出/中心扫过三组').resolve()
files=list(STAGE.iterdir());assert all(p.is_file() for p in files)
for p in sorted(files,key=lambda p:p.name==final):os.replace(p,OUT/p.name)
STAGE.rmdir()
print('REPLACED OLD VIDEOS',OUT/final,'TOTAL SECONDS',round(time.perf_counter()-start,1),flush=True)
