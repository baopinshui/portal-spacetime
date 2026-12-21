from pathlib import Path
import os,sys,shutil,copy,gzip,zipfile,json,uuid
from fractions import Fraction
from lxml import etree as X
from docx import Document
from docx.oxml.ns import qn
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1217-self'))
from sync import src,full,pr,srt,tree,visible,clean,captions,reword,write_srt,T,tc,width
def before(f):return w/('before-'+f.name)
def same(a,b):return a.read_bytes()==b.read_bytes()
for f in (src,full,srt):
    if not before(f).exists():shutil.copy2(f,before(f))
source=before(src)
assert same(src,source)
old=captions(before(pr))
disk=captions(w/'before-disk.prproj')
assert write_srt(disk)==before(srt).read_bytes()
assert old==[(a+dt,b+dt,z) for j,(a,b,z) in enumerate(disk) for dt in [274 if j>=525 else 0]]
text=visible(Document(source))
assert len(text)==608 and len(old)==607
assert [i for i,s in enumerate(text) if width(s)>30]==[460]
assert text[365]==old[365][2][:-1]+'，'
assert text[570:572]==['我们还可以玩些更炸裂的。','还记得非惯性门以形心为参考时钟的构造吗？']
assert old[381][2]=='回到构造原则的话题，'
A,B,C,D=[old[i][0] for i in (366,381,382,586)]
assert (A,B,C,D)==(102919,107400,107548,165163)
# Reuse one retired caption for the first new lead-in, clone one for the second.
order=[*range(366),*range(382,586),381,None,*range(366,381),*range(586,607)]
assert len(order)==len(text)
assert all(j in (365,570,571) or old[i][2]==text[j] for j,i in enumerate(order))
prefix=[round(sum(Fraction(round(width(s)*2)*150,23)+30 for s in text[570:k])) for k in range(570,573)]
intro=D-(C-A);target=intro+prefix[-1];delta=prefix[-1]-(C-B)
assert prefix==[0,173,451] and delta==303
def shift(pos):
    if pos<A*T:return 0
    if pos<B*T:return (target-A)*T
    if pos<D*T:return (A-C)*T
    return delta*T
def clock(pos):
    if B*T<=pos<C*T:return A*T
    return pos+shift(pos)
new=[]
for j,i in enumerate(order):
    if j in (570,571):
        a,b=[intro+v for v in prefix[j-570:j-568]]
    else:
        x,y,_=old[i];off=shift(x*T)//T
        a,b=x+off,y+off
    new.append((a,b,text[j]))
assert [b[0]-a[1] for a,b in zip(old,old[1:]) if a[1]!=b[0]]==[b[0]-a[1] for a,b in zip(new,new[1:]) if a[1]!=b[0]]
assert new[-1][1]==171372
def word():
    doc=Document(before(full))
    orig=[q.text for q in doc.paragraphs]
    assert clean(''.join(orig))==''.join(t for _,_,t in old)
    left,right=[doc.paragraphs[i] for i in [17,21]]
    runs=left.runs
    assert runs[30].text=='直觉。这个性质' and runs[42].text.endswith(old[381][2])
    carry=[copy.deepcopy(r._r) for r in runs[30:43]]
    carry[0].find(qn('w:t')).text=''.join(text[570:572])+'这个性质'
    carry[-1].find(qn('w:t')).text=runs[42].text[:-len(old[381][2])]
    for r in carry:right._p.append(r)
    runs[30]._r.find(qn('w:t')).text='直觉，'
    for r in runs[31:43]:left._p.remove(r._r)
    orig[17]=orig[17].replace(''.join(t for _,_,t in old[365:382]),text[365])
    orig[21]+=''.join(text[570:587])
    assert [q.text for q in doc.paragraphs]==orig
    with zipfile.ZipFile(before(full)) as base,zipfile.ZipFile(w/full.name,'w') as out:
        for info in base.infolist():
            data=base.read(info)
            if info.filename=='word/document.xml':data=X.tostring(doc._element,encoding='UTF-8',xml_declaration=True,standalone=True)
            out.writestr(info,data)
    result=Document(w/full.name)
    assert [q.text for q in result.paragraphs]==orig and clean(''.join(orig))==''.join(text)
    (w/srt.name).write_bytes(write_srt(new))
    (w/'cues.json').write_text(json.dumps(new,ensure_ascii=False,indent=1),'utf8')
    for i in (365,366,508,509,569,570,571,572,586,587,607):
        a,b,t=new[i];print(i+1,tc(a),tc(b),t)
if __name__=='__main__':word()
