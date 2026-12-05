from pathlib import Path
import json,subprocess,sys,time
d=Path('tmp/neck-light-lap')
for a,b,name in json.loads((d/'jobs.json').read_text('utf8')):
 files=[d/'final3'/('f%04d.jpg'%i) for i in range(a-23335,b-23335)]
 while not all(f.exists() and f.stat().st_size>1024 for f in files):time.sleep(1)
 subprocess.run([sys.executable,str(d/'encode.py'),str(d/'final3'),name+'.mp4',str(b-a),str(a-23335)],check=True)
 print(name,flush=True)
