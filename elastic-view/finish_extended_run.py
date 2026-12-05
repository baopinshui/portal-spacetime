"""Finish remaining shots after the active rolling batch, then validate the edit."""
import pathlib,sys,time,subprocess,json,hashlib
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parent;OUT=ROOT/'视频输出/滚转与翻转_十一段'
start=time.perf_counter()
while not (OUT/'06_dust_si_roll_exit.render.json').exists():
 if time.perf_counter()-start>7200:raise TimeoutError('Rolling render batch did not complete')
 time.sleep(5)
print('ROLLING BATCH COMPLETE; finishing remaining shots',flush=True)
subprocess.run([sys.executable,str(HERE/'extended_video_batch.py'),'render'],check=True,cwd=ROOT)
subprocess.run([sys.executable,str(HERE/'assemble_extended_video.py')],check=True,cwd=ROOT)
m=json.loads((OUT/'manifest.json').read_text(encoding='utf8'));rows=[]
for shot in m['shots']:
 r=json.loads((OUT/(shot['id']+'.render.json')).read_text(encoding='utf8'))
 assert r['frames']==600 and r['resolution']==[1920,1080] and r['fps']==60
 cap=HERE/shot['capture'];f=json.loads((cap/'frames.json').read_text(encoding='utf8'))
 assert len(f)==600
 rows.append(dict(id=shot['id'],renderSeconds=r['seconds'],firstCamera=f[0]['camera'],lastCamera=f[-1]['camera'],shaderSHA256=hashlib.sha256((cap/'solid.frag').read_bytes()).hexdigest()))
record=dict(shots=rows,renderSeconds=sum(r['renderSeconds'] for r in rows),framerate=60,duration=110,source='examples/extended-results',physicalStatesRecomputed=False,displaySampling='saved surface trajectories at 30 Hz, rendered at 60 fps; FEM stresses interpolate full-state checkpoints',panoramaFlipIsometry=dict(rotation=[-1,1,-1],translation=[-1,0,0]),physicalColor='elastic stress and dust strain bypass relativistic radiometry')
(OUT/'制作记录.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print('FINISHED',OUT/'滚转与翻转_介质与尘埃_110s.mp4',flush=True)
