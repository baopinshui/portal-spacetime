from pathlib import Path
from docx import Document
import re,json,difflib,unicodedata
O=Path(r'D:\传送门\剪辑\字幕切分');D=Document(r'D:\传送门\讲稿_一行一屏.docx');lines=[]
for p in D.paragraphs:
 t=p.text
 if p._p.xpath('./w:pPr/w:numPr'):
  assert t=='严格定域，即曲率只集中在有限大小的区域，';t='一，'+t
 lines.extend(s for s in t.split('\n') if s.strip())
count=lambda s:sum(.5 if c.isascii() and c.isalpha() else 1 for c in s if unicodedata.category(c)[0] not in 'PZC')
assert all(count(s)<=30 for s in lines)
allowed='所以我们直接为刚才求出的空间诱导度规'
for a,b in zip(lines,lines[1:]):
 assert unicodedata.category(a.rstrip()[-1]).startswith('P') or unicodedata.category(b.lstrip()[0]).startswith('P') or a.endswith(allowed),(a,b)
new=''.join(lines);orig=Document(r'D:\传送门\讲稿.docx');full=''.join(p.text for p in orig.paragraphs)
mask=[True]*len(full)
for m in re.finditer(r'（[^（）]*）|\([^()]*\)',full):mask[m.start():m.end()]=[False]*(m.end()-m.start())
indices=[i for i,v in enumerate(mask) if v];old=''.join(full[i] for i in indices)
ops=[]
for tag,a,b,c,d in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
 if tag=='equal':continue
 start=indices[a] if a<len(indices) else len(full);end=indices[b-1]+1 if b>a else start
 assert all(mask[start:end]);ops.append(dict(start=start,end=end,old=full[start:end],new=new[c:d]))
print(json.dumps(ops,ensure_ascii=False,indent=2))
(O/'同步准备.json').write_text(json.dumps(dict(new=new,ops=ops,screens=len(lines),max=max(map(count,lines)),mean=sum(map(count,lines))/len(lines)),ensure_ascii=False,indent=2),encoding='utf8')
