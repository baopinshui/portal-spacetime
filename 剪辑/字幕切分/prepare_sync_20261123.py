from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
import copy,re,json,hashlib
B=Path(r'D:\传送门'); O=B/'剪辑'/'字幕切分'/'同步_20261123';O.mkdir(exist_ok=True)
source=B/'讲稿_一行一屏.docx';d=Document(source);audit=[]
replacements=[
('门外是时空','门外的时空'),('如果常见中','如果场景中'),('用它链接门','用它连接门'),('守恒率','守恒律'),('正比与速度','正比于速度'),('探如另一侧','探入另一侧'),('应力只停留数帕','应力只停留在数帕'),
('“参考时钟“','“参考时钟”'),('速度。’“，那如果','速度。’，那如果'),('那你这时空不炸了吗？','那你这时空不炸了吗？”'),
('自然的给出','自然地给出'),('自然的提供','自然地提供'),('自然的进入','自然地进入'),('完美的回到','完美地回到'),('完美的接续','完美地接续'),('完美的保持','完美地保持'),('简单的推广','简单地推广'),('解析的得到','解析地得到'),('较为简单的看出','较为简单地看出'),('轻易的得出','轻易地得出'),('轻易的验证','轻易地验证'),('干净利落的被','干净利落地被'),('定量的让','定量地让'),
('门是局域的','门是定域的'),('门仍然是局域的','门仍然是定域的'),('零测地线','类光测地线'),('Optozorax','optozorax'),
('传送门B相对闵氏时空A','传送门B相对闵氏时空B'),('来到静止的门B附近，并以一个小速度进入门A','来到静止的门B附近，并以一个小速度进入门B'),('尘埃入射前相对门B中心','尘埃入射前相对门A中心'),('而禁止滚转门上的时间不一致','而禁止翻转门上的时间不一致'),
('即让门的“深度”和“厚度”一致','即让门的“固有厚度”和“厚度”一致'),('这个零角动量是近似的','这个零角速度是近似的'),('其出射角动量就是零','其出射角速度就是零'),
('对应的旋转共动系','对应的瞬时共动共转系'),('各自的固有随动坐标系','各自的瞬时共动共转系'),('从内侧转过门框来到','从内侧转过传送门边框来到')]
# Apply approved edits outside parentheses, preserving runs and formatting.
def bracket_mask(t):
 stack=[]; mask=[]
 for c in t:
  if c in '（(':stack.append(c)
  mask.append(bool(stack))
  if c in '）)':
   assert stack,repr(t)
   stack.pop()
 assert not stack
 return mask
for old,new in replacements:
 found=0
 for i,p in enumerate(d.paragraphs):
  t=p.text;mask=bracket_mask(t);hits=[m for m in re.finditer(re.escape(old),t) if not any(mask[m.start():m.end()])]
  for m in reversed(hits):
   spans=[];off=0
   for run in p.runs:spans.append((off,off+len(run.text),run));off+=len(run.text)
   assert off==len(p.text)
   touched=[v for v in spans if v[0]<m.end() and v[1]>m.start()]
   for k,(a,b,run) in enumerate(touched):run.text=run.text[:max(0,m.start()-a)]+(new if k==0 else '')+run.text[min(b-a,m.end()-a):]
   audit.append(dict(paragraph=i+1,old=old,new=new));found+=1
 assert found,(old,'not found')
# Source author edits remain authoritative.
alltext=''.join(p.text for p in d.paragraphs)
for s in ['借过了','无空间记忆','无记忆性','狄拉克带','即让门的“固有厚度”','将严格升格到非惯性坐标','我们构建出了性质相当良好，优美的这一个。','三，门是盘状的，','我们和我们看到的光']:assert s in alltext,s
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
d.save(O/source.name);n.save(O/'讲稿.docx')
(O/'字幕行.json').write_text(json.dumps(lines,ensure_ascii=False,indent=2),encoding='utf8')
(O/'校改记录.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
(O/'原文件校验.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,B/'讲稿.docx',B/'剪辑'/'传送门.prproj']},ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(dict(edits=len(audit),screens=len(lines),paragraphs=len(groups),labels=labels,long=long,max_width=max(map(width,lines))),ensure_ascii=False,indent=2))
