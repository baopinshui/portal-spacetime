from pathlib import Path
from docx import Document
import json,re,shutil,datetime
O=Path(r'D:\传送门\剪辑\字幕切分');data=json.loads((O/'同步准备.json').read_text(encoding='utf8'));path=Path(r'D:\传送门\讲稿.docx');backup=O/('讲稿_同步前备份_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.docx');shutil.copy2(path,backup)
doc=Document(path);oldparas=[p.text for p in doc.paragraphs];runs=[];offset=0
for p in doc.paragraphs:
 for r in p.runs:
  runs.append((offset,offset+len(r.text),r));offset+=len(r.text)
assert offset==sum(map(len,oldparas))
for op in reversed(data['ops']):
 a,b,t=op['start'],op['end'],op['new']
 if a==b:
  pos=next((x for x in runs if x[0]<=a<x[1]),None)
  if pos is None:pos=next(x for x in reversed(runs) if x[1]==a)
  s,e,r=pos;r.text=r.text[:a-s]+t+r.text[a-s:]
 else:
  touched=[x for x in runs if x[0]<b and x[1]>a]
  for k,(s,e,r) in enumerate(touched):
   left=max(a-s,0);right=min(b-s,e-s);r.text=r.text[:left]+(t if k==0 else '')+r.text[right:]
full=''.join(p.text for p in doc.paragraphs);assert re.sub(r'（[^（）]*）|\([^()]*\)','',full)==data['new']
assert re.findall(r'（[^（）]*）|\([^()]*\)',full)==re.findall(r'（[^（）]*）|\([^()]*\)',''.join(oldparas))
assert len(doc.paragraphs)==len(oldparas)
doc.save(path)
print('BACKUP',backup,'PARAGRAPHS',len(doc.paragraphs),'EDITS',len(data['ops']))
