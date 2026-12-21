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
for f in [src,full,srt,pr]:
    if not before(f).exists():shutil.copy2(f,before(f))
source=before(src)
assert same(src,source)
text=visible(Document(source))
old=captions(before(pr))
at=141132
I=next(j for j,(a,b,t) in enumerate(old) if a==at)
assert len(old)==606 and len(text)==607 and before(srt).read_bytes()==write_srt(old)
assert [t for a,b,t in old]==text[:I]+text[I+1:]
assert I==499 and old[I-1][1]==at and text[I]=='以防有观众不熟悉，optozorax的结论是这样的：'
assert [j for j,s in enumerate(text) if width(s)>30]==[476]
delta=480
new=old[:I]+[(at,at+delta,text[I])]+[(a+delta,b+delta,t) for a,b,t in old[I:]]
assert [t for a,b,t in new]==text and new[-1][1]==170795
assert [b[0]-a[1] for a,b in zip(old,old[1:]) if a[1]!=b[0]]==[b[0]-a[1] for a,b in zip(new,new[1:]) if a[1]!=b[0]]
def word():
    original=Document(before(full))
    assert clean(''.join(q.text for q in original.paragraphs))==''.join(t for a,b,t in old)
    prior=''.join(t for a,b,t in old[I-1:I+1])
    edited=''.join(text[I-1:I+2])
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
    for j in range(I-2,I+3):
        a,b,s=new[j];print(j+1,tc(a),tc(b),width(s),s)
    print('delta',delta,'end',tc(new[-1][1]))
if __name__=='__main__':word()
