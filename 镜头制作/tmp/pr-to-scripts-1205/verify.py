from pathlib import Path
import sys,json,subprocess,shutil
from PIL import Image,ImageDraw
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import lines,caps,old_doc,strip_brackets,bracket_mask,source,full,Document
assert lines==caps==json.loads((w/'target.json').read_text('utf8'))
assert strip_brackets(''.join(old_doc))==''.join(caps)
for name in (source,full):
 def aside(f):
  txt=''.join(p.text for p in Document(f).paragraphs)
  return ''.join(c for c,m in zip(txt,bracket_mask(txt)) if m)
 assert aside(name)==aside(w/'original'/name.name)
images=[]
for idx,pdf in enumerate(sorted(w.glob('*.pdf'))):
 prefix=w/('page'+str(idx))
 subprocess.run(['pdftoppm','-scale-to','520','-png',str(pdf),str(prefix)],check=True)
 import re
 files=sorted(w.glob(prefix.name+'-*.png'),key=lambda x:int(x.stem.split('-')[-1]))
 for f in files:
  im=Image.open(f).convert('RGB'); im.thumbnail((145,196)); images.append(im.copy())
canvas=Image.new('RGB',(145*8,200*((len(images)+7)//8)),'#bbb')
for i,img in enumerate(images):canvas.paste(img,(i%8*145,i//8*200))
canvas.save(w/'proof.jpg')
print(len(caps),'cues checked;',len(images),'pages')
