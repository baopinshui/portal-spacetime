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
assert [tuple(x) for x in expected[:359]]==original[:359]
for (a,b,t),(x,y,s) in zip(original[360:],expected[381:]):
    assert (a+6408,b+6408,t)==(x,y,s)
assert all(expected[i][1]==expected[i+1][0] for i in range(358,len(lines)-1))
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
frames=[expected[359][0]-1]+[a for a,b,s in expected[359:382]]
proof=(w.parent/'line-sync-1206/proof.jsx').read_text('utf-8-sig').replace('line-sync-1206/','line-sync-1206-morning/')
(w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]','var frames='+str(frames),proof),'utf-8-sig')
print('Verified 506 captions and all video/audio edits.',len(doc),'Word pages.')
