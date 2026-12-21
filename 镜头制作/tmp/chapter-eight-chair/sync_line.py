import os,zipfile,sys,shutil
from pathlib import Path
from docx import Document
d=Path(__file__).resolve().parent
root=d.parents[1]
os.chdir(root)
sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import captions
old='但当我们携带一把尺子绕房间行进一圈，会发现尺子变短了；'
new=old.replace('尺子变短','场景变小')
a,b=old.encode(),new.encode()
assert len(a)==len(b)
main=Path('讲稿.docx')
line=Path('讲稿_一行一屏.docx')
srt=Path('剪辑/传送门_字幕.srt')
pr=Path('剪辑/传送门.prproj')
assert (130640,130996,new) in captions(pr)
assert sum(new in p.text for p in Document(line).paragraphs)==1
before=main.read_bytes(); orig=srt.read_bytes()
assert orig.count(a)==1 and orig.count(b)==0
dest=d/'line-copy';dest.mkdir(exist_ok=False)
for f in (main,srt):shutil.copy2(f,dest/f.name)
tmp=d/'同步稿.docx'
xml='word/document.xml'
with zipfile.ZipFile(main) as z,zipfile.ZipFile(tmp,'w') as o:
    assert z.read(xml).count(a)==1
    for entry in z.infolist():
        data=z.read(entry)
        o.writestr(entry,data.replace(a,b) if entry.filename==xml else data)
with zipfile.ZipFile(main) as z,zipfile.ZipFile(tmp) as o:
    assert all(o.read(n)==(z.read(n).replace(a,b) if n==xml else z.read(n)) for n in z.namelist())
left=[p.text.replace(old,new) for p in Document(main).paragraphs]
assert left==[p.text for p in Document(tmp).paragraphs]
other=d/'同步.srt'
other.write_bytes(orig.replace(a,b))
assert main.read_bytes()==before and srt.read_bytes()==orig
os.replace(tmp,main);os.replace(other,srt)
assert (dest/main.name).exists() and srt.read_bytes().replace(b,a)==orig
print('同步完成',new,len(left),next(x for x in orig.replace(a,b).decode('utf-8-sig').split('\r\n\r\n') if new in x))
