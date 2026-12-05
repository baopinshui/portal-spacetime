from pathlib import Path
import sys,shutil,json
from difflib import SequenceMatcher
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import lines,caps,old_doc,strip_brackets,source,full,width
from docx import Document
before=w/'original'
before.mkdir(exist_ok=True)
assert len(lines)==len(caps) and strip_brackets(''.join(old_doc))==''.join(lines)
changes=[(i,a,b) for i,(a,b) in enumerate(zip(lines,caps)) if a!=b]
assert max(map(width,caps))<=30
steps=[]
for file in (source,full):
    backup=before/file.name
    assert not backup.exists()
    shutil.copy2(file,backup)
    txt='\r'.join(p.text for p in Document(file).paragraphs)
    for _,old,new in changes:
        assert txt.count(old)==1,(file,old)
        for op,i,j,k,l in reversed(SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
            if op!='equal':steps.append(dict(file=file.name,start=txt.index(old)+i,end=txt.index(old)+j,old=old[i:j],new=new[k:l]))
    assert not any(ord(c)>65535 for c in txt[:max(s['end'] for s in steps if s['file']==file.name)])
(w/'steps.json').write_text(json.dumps(sorted(steps,key=lambda s:-s['start']),ensure_ascii=False),'utf-8-sig')
(w/'target.json').write_text(json.dumps(caps,ensure_ascii=False),'utf8')
print([i+1 for i,a,b in changes])
