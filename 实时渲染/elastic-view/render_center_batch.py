import pathlib,sys,subprocess,time,json
HERE=pathlib.Path(__file__).resolve().parent
OUT=HERE.parent/'视频输出'/'中心扫过三组'
start=time.perf_counter()
first=OUT/'rel_entry.render.json'
while not first.exists():
 if time.perf_counter()-start>3600:raise TimeoutError('First view did not finish')
 time.sleep(2)
for case,view in [('rel','exit'),('soft','entry'),('soft','exit'),('hard','entry'),('hard','exit')]:
 name=f'{case}_{view}';output=OUT/f'{name}.webm'
 print('BEGIN',name,flush=True)
 subprocess.run([sys.executable,str(HERE/'render_movie.py'),str(output),f'--capture=video-{case}-{view}'],check=True)
 print('FINISHED',name,flush=True)
subprocess.run([sys.executable,str(HERE/'assemble_center_videos.py')],check=True)
print('BATCH COMPLETE',round(time.perf_counter()-start,1),flush=True)
