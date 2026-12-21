from pathlib import Path
import json,re,unicodedata,hashlib
from zipfile import ZipFile
from lxml import etree as E
from docx import Document
from docx.shared import Cm,Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
O=Path(r'D:\传送门\剪辑\字幕切分');source=Path(r'D:\传送门\讲稿.docx')
hash_before=hashlib.sha256(source.read_bytes()).hexdigest()
with ZipFile(source) as z:r=E.fromstring(z.read('word/document.xml'))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
original=''.join(''.join(p.xpath('.//w:t/text()',namespaces=ns)) for p in r.findall('.//w:body/w:p',ns))
text=re.sub(r'（[^（）]*）|\([^()]*\)','',original)
def count(s):
 return sum(.5 if c.isascii() and c.isalpha() else 1 for c in s if unicodedata.category(c)[0] not in 'PZC')
bounds={0:0,len(text):0}
for m in re.finditer(r'[，。！？；：、,!?;:]|——|……',text):
 end=m.end()
 if end<len(text) and text[end] in '”’':end+=1
 bounds[end]=0
# Opening quote is an existing punctuation boundary; used only if needed.
pos=text.index('“当你把小传送门放进大传送门时');bounds[pos]=30
cuts=['所以我们直接为刚才求出的空间诱导度规','通过嵌入4+1d平直时空的3+1d超曲面','而这个过程中传送门携带的巨大负动量和动能','传送门的门框上的高频模态会在任意小微扰后']
mandatory={text.index(s)+len(s) for s in cuts}
for m in re.finditer(r'[。！？][”’]?',text):mandatory.add(m.end())
for p in mandatory:bounds[p]=0
positions=sorted(bounds);cost={0:0};prev={}
for b in positions[1:]:
 for a in reversed(positions):
  if a>=b:continue
  length=count(text[a:b])
  if length>30:break
  if length==0 or a not in cost or any(a<p<b for p in mandatory):continue
  # Encourage approximately 19-20 characters while respecting natural sentence ends.
  penalty=6+(length-19)**2*.12+max(0,10-length)**2*.8+bounds[b]
  penalty+=20*len(re.findall(r'[。！？].',text[a:b]))
  value=cost[a]+penalty
  if value<cost.get(b,float('inf')):cost[b]=value;prev[b]=a
assert len(text) in prev,'Unresolved overlong fragment'
lines=[];b=len(text)
while b: a=prev[b];lines.append(text[a:b]);b=a
lines.reverse()
assert ''.join(lines)==text
assert max(map(count,lines))<=30
assert '有以传送门仙人optozorax为首的不同爱好者解答过这个问题，' in lines
(O/'分屏结果.json').write_text(json.dumps([dict(screen=i+1,text=t,width=count(t)) for i,t in enumerate(lines)],ensure_ascii=False,indent=2),encoding='utf8')
if '--preview' in __import__('sys').argv:
 print('screens',len(lines),'average',sum(map(count,lines))/len(lines),'max',max(map(count,lines)));print('\n'.join(lines));raise SystemExit
D=Document();sec=D.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=sec.bottom_margin=Cm(1.7);sec.left_margin=sec.right_margin=Cm(1.7)
style=D.styles['Normal'];style.font.name='Microsoft YaHei';style.font.size=Pt(11);style._element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft YaHei')
style.paragraph_format.space_after=Pt(3);style.paragraph_format.line_spacing=Pt(17)
for t in lines:
 p=D.add_paragraph(t);p.paragraph_format.keep_together=True;p.paragraph_format.widow_control=False
 # Prevent Word from expanding Latin/CJK spacing beyond the planned single line.
 for name in ['autoSpaceDE','autoSpaceDN']:
  el=OxmlElement('w:'+name);el.set(qn('w:val'),'0');p._p.get_or_add_pPr().append(el)
out=Path(r'D:\传送门\讲稿_一行一屏.docx');D.save(out)
assert ''.join(p.text for p in Document(out).paragraphs)==text
assert hashlib.sha256(source.read_bytes()).hexdigest()==hash_before
stats=dict(screens=len(lines),average=sum(map(count,lines))/len(lines),maximum=max(map(count,lines)),source_sha256=hash_before,source_unchanged=True,content_exact_except_parentheses=True,approved_nonpunctuation_cuts=4)
(O/'核验.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(stats,ensure_ascii=False))
