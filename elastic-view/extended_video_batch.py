"""Resumable offline capture/render stages; original numerical states are read only."""
import pathlib,json,sys,subprocess,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parent;OUT=ROOT/'视频输出/滚转与翻转_十一段'
m=json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
mode=sys.argv[1] if len(sys.argv)>1 else 'prepare'
names=sys.argv[2:];start=time.perf_counter()
for shot in m['shots']:
 if names and shot['id'] not in names:continue
 cap=HERE/shot['capture'];name=shot['id'];print('BEGIN',mode,name,flush=True)
 if mode=='prepare':
  if (cap/'frames.json').exists():continue
  cmd=['node',str(HERE/'capture_extended.cjs'),shot['asset'].removesuffix('.psolid.gz'),'0',f"--scene={shot['scene']}",'--movie=full',f"--outdir={shot['capture']}",'--cut','--axis=1',f"--color={2 if shot['name'].startswith('dust') else 1}",'--width=1920','--height=1080','--no-micro']
 else:
  suffix='_preview' if mode=='preview' else ''
  output=OUT/(name+suffix+'.mp4')
  if output.with_suffix('.render.json').exists():continue
  cmd=[sys.executable,str(HERE/'render_extended.py'),str(output),f"--capture={shot['capture']}"]
  if mode=='preview':cmd.append('--preview')
 log=OUT/(name+'.'+mode+'.log')
 with log.open('w',encoding='utf8') as f:subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
 print('DONE',name,'elapsed',round(time.perf_counter()-start,1),flush=True)
print('COMPLETE',mode,flush=True)
