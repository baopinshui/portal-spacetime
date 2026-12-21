from pathlib import Path
import json,subprocess
from make import p,ff
fn=p/'manifest.json'
items=json.loads(fn.read_text('utf8'))
fixed=[]
for row in items:
 if row['i'] in (254,265):continue
 if row['b']-row['a']==1:
  src=Path(row['path']);dst=src.with_name(src.stem+'_60fps.mov')
  subprocess.run([str(ff),'-v','error','-y','-i',str(src),'-vf','tpad=stop_mode=clone:stop=2','-c:v','qtrle','-pix_fmt','argb','-r','60','-frames:v','3',str(dst)],check=True)
  row['path']=str(dst)
 fixed.append(row)
fn.write_text(json.dumps(fixed,ensure_ascii=False),'utf8')

