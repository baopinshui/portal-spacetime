from read_caps import *
from fractions import Fraction as F
from zipfile import ZipFile
old=sorted(get(B/'tmp/line-sync-1130/传送门.prproj'),key=lambda t:int(t[0]))
a=sorted(a,key=lambda t:int(t[0]))
for i in [131,132,133,134,135,136,145,146,147,148,149,150,151]:
 print(i+1,*[int(v)//4233600000 for v in a[i][:2]],caps[i],'|',*[int(v)//4233600000 for v in old[i][:2]],dec(base64.b64decode(old[i][2])))
print('full==caps',strip_brackets(''.join(p.text for p in d_full.paragraphs))==''.join(caps))
for i,p in enumerate(d_full.paragraphs):
 if '通过传送门外的路径' in p.text: print(i,[r.text[r.text.find('通过传送门外的路径')-30:r.text.find('通过传送门外的路径')+150] for r in p.runs if '通过传送门外的路径' in r.text])
print('source edit since last sync',[(i+1,x.text,y.text) for i,(x,y) in enumerate(zip(Document(B/'tmp/line-sync-1130/before-讲稿_一行一屏.docx').paragraphs,d.paragraphs)) if x.text!=y.text][:8])
