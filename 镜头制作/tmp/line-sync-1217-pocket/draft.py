from pathlib import Path
import sys,os,zipfile,shutil,gzip,json,copy,uuid
from fractions import Fraction
from docx import Document
from lxml import etree as X
w=Path(__file__).resolve().parent
sys.path[:0]=[str(w.parent/'line-sync-1217-self'),str(Path.home()/'.codex/plugins/cache/openai-primary-runtime/documents/26.1215.10338/skills/documents/scripts')]
from sync import src,full,pr,srt,tree,visible,clean,captions,reword,write_srt,T,tc,width
from docx_ooxml_patch import replace_plain_text
def before(file):return w/('before-'+file.name)
def same(a,b):return a.read_bytes()==b.read_bytes()
source=w/src.name
if not source.exists():shutil.copy2(src,source)
assert same(src,source)
doc=Document(source)
live=(w/'live.txt').read_bytes().decode('utf8').replace('\v','\n').split('\r')[:-1]
assert [p.text for p in doc.paragraphs]==live
text=visible(doc)
old=captions(before(pr))
assert len(old)==601 and len(text)==606 and before(srt).read_bytes()==write_srt(old)
assert [t for a,b,t in old[:495]+old[497:]]==text[:495]+text[502:]
assert old[495][0]==140210 and old[496][1]==140733 and old[497][0]==140733
assert text[495:502]==live[513:520] and max(map(width,text[495:502]))<=30
assert [j for j,s in enumerate(text) if width(s)>30]==[476]
lengths=[Fraction(round(width(t)*2)*150,23)+30 for t in text[495:502]]
bounds=[old[495][0]+round(sum(lengths[:i])) for i in range(len(lengths)+1)]
delta=bounds[-1]-old[496][1]
new=old[:495]+list(zip(bounds,bounds[1:],text[495:502]))+[(a+delta,b+delta,t) for a,b,t in old[497:]]
assert delta==1089 and [t for a,b,t in new]==text
assert [b[0]-a[1] for a,b in zip(old,old[1:]) if a[1]!=b[0]]==[b[0]-a[1] for a,b in zip(new,new[1:]) if a[1]!=b[0]]
def word():
    original=Document(before(full))
    assert clean(''.join(q.text for q in original.paragraphs))==''.join(t for a,b,t in old)
    prior=''.join(t for a,b,t in old[495:497])
    edited=''.join(text[495:502])
    para,=[q for q in original.paragraphs if prior in q.text]
    assert len(para.runs)==1
    replace_plain_text(para._p,prior,edited)
    with zipfile.ZipFile(before(full)) as base, zipfile.ZipFile(w/full.name,'w') as out:
        for item in base.infolist():
            buf=base.read(item)
            if item.filename=='word/document.xml':
                assert buf.count(prior.encode())==1
                buf=buf.replace(prior.encode(),edited.encode())
            out.writestr(item,buf)
    check=Document(w/full.name)
    assert [q.text for q in check.paragraphs]==[q.text for q in original.paragraphs]
    assert clean(''.join(q.text for q in check.paragraphs))==''.join(text)
    (w/srt.name).write_bytes(write_srt(new))
    (w/'cues.json').write_text(json.dumps(new,ensure_ascii=False,indent=1),'utf8')
    for j in range(494,505):
        a,b,s=new[j];print(j+1,tc(a),tc(b),width(s),s)
    print('delta',delta,'end',tc(new[-1][1]))
if __name__=='__main__':word()
