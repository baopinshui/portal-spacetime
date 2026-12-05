from pathlib import Path
import sys,json,subprocess
from PIL import Image
w=Path('tmp/lines-to-pr-1205');sys.path.insert(0,'tmp/line-sync-1204')
from examine import *
want=json.loads((w/'expected.json').read_text('utf8'))
assert list(map(list,zip(starts,ends,caps)))==want and caps==lines
assert strip_brackets(''.join(old_doc))==''.join(lines)
old=json.loads((w/'live-full.json').read_text('utf8'));assert len(old)==len(old_doc) and sum(x!=y for x,y in zip(old,old_doc))==1
br=lambda raw:''.join(c for c,flag in zip(raw,bracket_mask(raw)) if flag)
assert br(''.join(old))==br(''.join(old_doc))
before=X.fromstring(gzip.decompress((w/'on-close.prproj').read_bytes()));after=X.fromstring(gzip.decompress(project.read_bytes()))
def cuts(r,t): return sorted((e.findtext('.//Start') or '0',e.findtext('.//End') or '0') for e in r.findall(t))
for t in ['VideoClipTrackItem','AudioClipTrackItem','VideoTransitionTrackItem','AudioTransitionTrackItem']:assert cuts(before,t)==cuts(after,t)
subprocess.run(['pdftoppm','-scale-to','420','-png',str(w/'讲稿.docx.pdf'),str(w/'page')],check=True)
sheet=Image.new('RGB',(800,760),'#aaa')
for i,path in enumerate(sorted(w.glob('page-*.png'))):
 im=Image.open(path);im.thumbnail((195,250));sheet.paste(im,(i%4*200,i//4*254))
for i,path in enumerate(sorted(w.glob('pr-*.png'))):
 im=Image.open(path).crop((0,860,1920,1080));im.thumbnail((790,76));sheet.paste(im,(5,508+79*i))
sheet.save(w/'proof.jpg')
print('Verified',len(caps),'max chars',max(map(width,caps)))
