from pathlib import Path
import json,re,sys,gzip,xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
import pypdfium2 as pdfium
from docx import Document

w=Path(__file__).resolve().parent
root=w.parents[1]
expected=json.loads((w/'expected.json').read_text('utf8'))
source=w.parent/'line-sync-1204';sys.path.insert(0,str(source))
from examine import width,lines,strip_brackets
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
project=root/'剪辑/传送门.prproj'
assert [list(t) for t in captions(project)]==expected
assert [t for a,b,t in expected]==lines and max(map(width,lines))==30
full=[p.text for p in Document(root/'讲稿.docx').paragraphs]
assert full==json.loads((w/'expected-full.json').read_text('utf8')) and strip_brackets(''.join(full))==''.join(lines)
original=captions(w/'before-传送门.prproj')
assert [tuple(x) for x in expected[:370]]==original[:370]
assert [(a+174,b+174,t) for a,b,t in original[371:]]==[tuple(t) for t in expected[372:]]
assert expected[370][0]==original[370][0]
src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
ns=dict(gzip=gzip,E=ET)
exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
def media_rows(path):
    return [r for r in ns['track_rows'](path) if r[1] in ('VideoClipTrack','AudioClipTrack')]
assert media_rows(project)==media_rows(w/'before-传送门.prproj')
doc=pdfium.PdfDocument(w/'讲稿.docx.pdf')
out=Image.new('RGB',(4*350,2*514),'#34383d')
for i,p in enumerate(doc):
    img=p.render(scale=1.35).to_pil().convert('RGB')
    img.save(w/f'page-{i+1}.png')
    text=p.get_textpage().get_text_range().strip()
    assert text and '\ufffd' not in text
    img.thumbnail((344,492));x=i%4*350;y=i//4*514
    out.paste(img,(x,y));ImageDraw.Draw(out).text((x+4,y+493),str(i+1))
out.save(w/'pages.jpg',quality=93)
print('Verified',len(expected),'captions and',len(doc),'pages')
