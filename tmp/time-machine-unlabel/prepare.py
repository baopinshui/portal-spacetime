from pathlib import Path
import re,os
s=Path('tmp/time-machine-pass');d=Path('tmp/time-machine-unlabel')
p=s/'shot.js';old=p.read_text('utf-8-sig');new,n=re.subn(r' function panelName\(.*?\n \}\n','',old,flags=re.S);assert n==1
new,n=re.subn(r'  const titleAlpha=.*?\n  if\(titleAlpha\).*?\n','',new);assert n==1 and 'panelName' not in new
(d/'shot.js').write_text(new,'utf8');p.write_text(new,'utf8')
r=(s/'render.cjs').read_text('utf-8-sig');r=r.replace('Array.from({length:2207},(_,i)=>i)','Array.from({length:619},(_,i)=>i+761)');(d/'render.cjs').write_text(r,'utf8')
dest=d/'delivery';dest.mkdir(exist_ok=True)
for i in range(2207):
 if 761<=i<=1379:continue
 f='f%04d.jpg'%i;os.link(s/'delivery'/f,dest/f)
