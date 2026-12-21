from pathlib import Path
from collections import Counter
import base64,struct,re,json,difflib
from docx import Document
B=Path.cwd();D=B/'tmp/line-sync-clock-values'
exec((B/'tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
a=get(scancap.p)
def dec(raw):
    hits=[]
    for i in range(4,len(raw)-4,4):
        n=struct.unpack_from('<I',raw,i)[0]
        if not 1<=n<=len(raw)-i-5 or raw[i+4+n]: continue
        try:s=raw[i+4:i+4+n].decode('utf-8')
        except UnicodeError:continue
        if all(c.isprintable() or c in '\n\r' for c in s) and any('\u3400'<=c<='\u9fff' for c in s):hits.append(s)
    assert len(hits)==1,hits
    return hits[0]
caps=[dec(base64.b64decode(x[2])) for x in sorted(a,key=lambda a:int(a[0]))]
s=(B/'剪辑/字幕切分/prepare_sync_20261124.py').read_text('utf8')
from docx.oxml.ns import qn
exec(s[s.index('source=B/'):s.index('import unicodedata')].replace("source=B/'讲稿_一行一屏.docx'","source=D/'latest.docx'"))
print('screens',len(lines),len(caps),'raw newlines',sum(('\r' in t or '\n' in t) for t in caps))
for t,i,j,k,l in difflib.SequenceMatcher(None,lines,caps,autojunk=False).get_opcodes():
 if t!='equal':print(i+1,j,k+1,l,lines[i:j],'=>',caps[k:l])
d_full=Document(B/'讲稿.docx')
print('full matches line doc',strip_brackets(''.join(p.text for p in d_full.paragraphs))==''.join(lines))
(D/'caps.json').write_text(json.dumps(caps,ensure_ascii=False),'utf8')

import unicodedata
def width(t):return sum(.5 if c.isascii() and c.isalpha() else 1 for c in t if unicodedata.category(c)[0] not in 'PZC')
print("overlength",[(i+1,width(t),t) for i,t in enumerate(lines) if width(t)>30])
print("asides", [(i+1,p.text[:100]) for i,p in enumerate(d.paragraphs) if '(' in p.text or '（' in p.text][:20])



