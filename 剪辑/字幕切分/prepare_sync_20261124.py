from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
import copy,re,json,hashlib
B=Path(r'D:\传送门'); O=B/'剪辑'/'字幕切分'/'同步_20261124';O.mkdir(exist_ok=True)
source=B/'讲稿_一行一屏.docx';d=Document(source);audit=[]
def bracket_mask(t):
 stack=[];mask=[]
 for c in t:
  if c in '（(':stack.append(c)
  mask.append(bool(stack))
  if c in '）)':
   assert stack
   stack.pop()
 assert not stack
 return mask
alltext=''.join(p.text for p in d.paragraphs)
# Resolve the four native Word list labels, including the list that starts at two.
labels={};counters={'10':0,'11':1}
for i,p in enumerate(d.paragraphs):
 n=p._p.xpath('./w:pPr/w:numPr/w:numId')
 if n:
  key=n[0].get(qn('w:val'));assert key in counters; counters[key]+=1;labels[i]='一二三四'[counters[key]-1]+'，'
def strip_brackets(t):
 mask=bracket_mask(t);return ''.join(c for c,m in zip(t,mask) if not m)
lines=[];groups=[];current=''
for i,p in enumerate(d.paragraphs):
 t=strip_brackets(p.text)
 if not t.strip():
  if current:groups.append(current);current=''
  continue
 t=labels.get(i,'')+t
 # Keep source section boundaries, and give each enumerated property its own natural paragraph.
 if (i in labels or re.match('^[一二三四]，',t) or t.startswith('现在，有了我们希望的性质')) and current:groups.append(current);current=''
 for s in t.split('\n'):
  if s.strip():lines.append(s);current+=s
if current:groups.append(current)
import unicodedata
width=lambda t:sum(.5 if c.isascii() and c.isalpha() else 1 for c in t if unicodedata.category(c)[0] not in 'PZC')
long=[dict(screen=i+1,width=width(s),text=s) for i,s in enumerate(lines) if width(s)>30]
# Preserve original manuscript's existing aside at its unchanged local anchor.
n=Document(B/'讲稿.docx');oldfull=''.join(p.text for p in n.paragraphs)
asides=re.findall(r'（[^（）]*）|\([^()]*\)',oldfull)
for m in re.finditer(r'（[^（）]*）|\([^()]*\)',oldfull):
 anchor=oldfull[max(0,m.start()-25):m.start()];matches=[j for j,g in enumerate(groups) if anchor in g];assert len(matches)==1,(anchor,matches)
 j=matches[0];groups[j]=groups[j].replace(anchor,anchor+m.group(),1)
base=copy.deepcopy(n.paragraphs[0]._p);template=copy.deepcopy(n.paragraphs[0].runs[0]._r.rPr)
body=n._element.body
for e in list(body):
 if e.tag!=qn('w:sectPr'):body.remove(e)
for text in groups:
 p=n.add_paragraph();pr=base.find(qn('w:pPr'))
 if pr is not None:p._p.insert(0,copy.deepcopy(pr))
 run=p.add_run(text)
 if template is not None:run._r.insert(0,copy.deepcopy(template))
assert strip_brackets(''.join(p.text for p in n.paragraphs))==''.join(lines)
assert re.findall(r'（[^（）]*）|\([^()]*\)',''.join(p.text for p in n.paragraphs))==asides
source_brackets=re.findall(r'（[^（）]*）|\([^()]*\)\s*',''.join(p.text for p in Document(source).paragraphs))
assert re.findall(r'（[^（）]*）|\([^()]*\)\s*',alltext)==source_brackets
n.save(O/'讲稿.docx')
(O/'字幕行.json').write_text(json.dumps(lines,ensure_ascii=False,indent=2),encoding='utf8')
(O/'校改记录.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
(O/'原文件校验.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,B/'讲稿.docx',B/'剪辑'/'传送门.prproj']},ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(dict(edits=len(audit),screens=len(lines),paragraphs=len(groups),labels=labels,long=long,max_width=max(map(width,lines))),ensure_ascii=False,indent=2))
