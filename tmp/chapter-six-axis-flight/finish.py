from pathlib import Path
import sys,subprocess,time
from compose import w,cache,make
from encode import cuts
(cache/'delivery').mkdir(exist_ok=True)
for a,b,n in cuts:
 for k in range(a,b):
  f=f'f{k:04d}.jpg'
  for folder in (['full','desk'] if k<534 else ['full']):
   p=cache/folder/f
   deadline=time.monotonic()+90
   while True:
    if p.exists() and p.stat().st_size>2000:
     with p.open('rb') as h:
      h.seek(-2,2)
      if h.read()==b'\xff\xd9':break
    if time.monotonic()>deadline:raise TimeoutError(p)
    time.sleep(.15)
  make(k)
 subprocess.run([sys.executable,str(w/'encode.py'),str(a)],check=True)
