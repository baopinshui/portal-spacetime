from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from difflib import SequenceMatcher
from copy import deepcopy
import re,json,sys,unicodedata
w=Path(__file__).resolve().parent
base=w.parents[1]
linefile='讲稿_一行一屏.docx'; wholefile='讲稿.docx'
pairs={
195:('t_ba=tbb','t_ba=t_bb'),
199:('任意的再次体验这个过程','任意地再次体验这个过程。'),
204:('分别展现出尺缩','分别展现出尺缩。'),
248:('走到了胡同','走到了死胡同'),
292:('冲进其，','冲进其中，'),
307:('清楚的看到','清楚地看到'),
338:('解析地得到一些解析的守恒律','得到一些解析的守恒律'),
381:('真实的终结','真实地终结'),
397:('从刚才的尘埃出射翻转门结果','从刚才尘埃穿过翻转门的结果中'),
428:('“潮汐速度“','“潮汐速度”'),
439:('mc的','MC的'),
459:('而我们解锁这个条件','而我们解除这个限制'),
481:('相应的快了一倍','相应地快了一倍'),
482:('线度变为了原先的一倍','线度变为了原先的两倍'),
493:('则是尺度和乐作用在光四动量的模长产生的。','则是尺度和乐对光的四动量产生缩放的结果。'),
495:('与optozorax的结论一致的，','与optozorax的结论一致，'),
500:('没有如预期的变成“无限反传送门“','没有如预期那样变成“无限反传送门”'),
501:('“等大波“','“等大波”'),
504:('不断延申','不断延伸'),
506:('自然的实现','自然地实现'),
512:('无挤压和拉伸的塞进','无挤压和拉伸地塞进'),
567:('正比于速度的，','正比于速度平方的，'),
572:('在3m/s以不同角度撞向门框','以3m/s的速度从不同角度撞向门框'),
598:('时空实时渲染，','时空实时渲染器，'),
}
def ops(a,b):
 return [(i,j,b[k:l]) for op,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']
def patch(p,t):
 orig=p.text
 rs=p.runs
 assert ''.join(r.text for r in rs)==orig
 starts=[];a=0
 for r in rs:starts.append(a);a+=len(r.text)
 for i,j,s in reversed(ops(orig,t)):
  # Edit just the differing span, in the style of its first character.
  a=next((z for z in range(len(rs)) if starts[z]+len(rs[z].text)>i),len(rs)-1)
  b=next((z for z in range(a,len(rs)) if starts[z]+len(rs[z].text)>=j),len(rs)-1)
  left=rs[a].text[:i-starts[a]];right=rs[b].text[j-starts[b]:]
  if a==b:rs[a].text=left+s+right
  else:
   rs[a].text=left+s;rs[b].text=right
   for n in range(a+1,b):rs[n].text=''
 assert p.text==t,(p.text,t)
def clean(s):
 lvl=0;out=[]
 for ch in s:
  if ch in '（(':lvl+=1
  if lvl==0:out.append(ch)
  if ch in '）)':lvl-=1
  assert lvl>=0
 assert lvl==0
 return ''.join(out)
def visible(doc):
 index={'10':0,'11':1};out=[]
 for p in doc.paragraphs:
  lab=p._p.xpath('./w:pPr/w:numPr/w:numId')
  text=clean(p.text)
  if lab:
   z=lab[0].get(qn('w:val')); index[z]+=1
   text='一二三四'[index[z]-1]+'，'+text
  out.extend(t for t in text.split('\n') if t.strip())
 return out
def width(t):return sum(.5 if c.isascii() and c.isalpha() else 1 for c in t if unicodedata.category(c)[0] not in 'PZC')
def save_json(file,obj): (w/file).write_text(json.dumps(obj,ensure_ascii=False,indent=1),'utf8')
def check(lp,fp):
 doc=Document(lp);full=Document(fp)
 v=visible(doc)
 assert v==json.loads((w/'lines.json').read_text('utf8'))
 assert clean(''.join(x.text for x in full.paragraphs))==''.join(v)
 assert [x.text for x in doc.paragraphs]==json.loads((w/'expectedparas.json').read_text('utf8'))
 assert [x.text for x in full.paragraphs]==json.loads((w/'fullparas.json').read_text('utf8'))
 assert [j+1 for j,t in enumerate(v) if width(t)>30]==[477]
 return v
def main():
 doc=Document(w/('before-'+linefile))
 full=Document(w/('before-'+wholefile))
 old=[p.text for p in doc.paragraphs];prev=visible(doc)
 origfull=[p.text for p in full.paragraphs]
 srt=[z.split('\n',2)[-1] for z in (w/'before-传送门_字幕.srt').read_text('utf-8-sig').strip().split('\n\n')]
 assert len(srt)==531 and clean(''.join(origfull))==''.join(srt)
 assert len(old)==627 and len(prev)==599 and len(origfull)==23
 edits=[];n=0;wcount=0
 for k,p in enumerate(doc.paragraphs):
  if not p.text.strip():continue
  n+=1
  a=b=p.text
  if n in pairs:
   src,tgt=pairs[n];assert a.count(src)==1,(n,a)
   b=b.replace(src,tgt)
  if 'weyl' in b:
   wcount+=b.count('weyl');b=b.replace('weyl','Weyl')
  if n in (445,518,520):assert a==b
  if a!=b:
   edits.append(dict(line=n,paragraph=k,old=a,new=b,ops=ops(a,b)))
   patch(p,b)
 assert n==601 and wcount==11
 assert len(edits)==len(set(pairs)|{453,456,459,461,463,466,472,473,475,476,505})
 now=visible(doc)
 assert len(now)==len(prev)==599
 print('Changed',len(edits),'paragraphs. Caption changes from Word',sum(a!=b for a,b in zip(prev,now)))
 print('Longest:',[(i+1,width(t),t) for i,t in enumerate(now) if width(t)>=30])
 save_json('edits.json',edits);save_json('lines.json',now);save_json('unmodified.json',old)
 save_json('expectedparas.json',[p.text for p in doc.paragraphs])
 doc.save(w/linefile)
 # The existing complete manuscript has its own paragraph breaks and a single aside.
 # Keep the aside and formatting, and insert the two new paragraphs before the old recap.
 origpars=full.paragraphs
 def adjust(idx,old,new):
  assert clean(origfull[idx])==old
  if old!=new:
   assert origfull[idx]==old
   patch(origpars[idx],new)
 bounds=[0]
 for t in origfull:
  z=bounds[-1];b=z
  while b<len(srt) and len(''.join(srt[z:b]))<len(clean(t)):b+=1
  assert ''.join(srt[z:b])==clean(t)
  bounds.append(b)
 print('full boundaries',bounds)
 assert bounds[19:22]==[434,495,510]
 for j in range(19):
  z,b=bounds[j:j+2]
  adjust(j,''.join(srt[z:b]),''.join(now[z:b]))
 adjust(19,''.join(srt[434:495]),''.join(now[517:578]))
 for j in [21,22]:
  z,b=bounds[j:j+2]
  adjust(j,''.join(srt[z:b]),''.join(now[z+68:b+68]))
 p=origpars[20]
 assert len(p.runs)==1 and p.text==''.join(srt[495:510])
 from docx.text.paragraph import Paragraph
 def copy_p(p):
  np=deepcopy(p._p)
  for a in list(np.attrib):
   if a.endswith(('paraId','textId')):del np.attrib[a]
  return Paragraph(np,p._parent)
 extra=copy_p(p)
 p.runs[0].text=''.join(now[434:455]);extra.runs[0].text=''.join(now[455:517])
 origpars[19]._p.addprevious(p._p)
 origpars[19]._p.addprevious(extra._p)
 assert len(full.paragraphs)==24
 save_json('fullparas.json',[p.text for p in full.paragraphs])
 full.save(w/wholefile)
 check(w/linefile,w/wholefile)
 print('Checked whole and lines',len(now),'cues')
if __name__=='__main__':main()
