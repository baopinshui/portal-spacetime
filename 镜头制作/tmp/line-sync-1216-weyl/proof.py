from pathlib import Path
import sys, re
from PIL import Image
import pypdfium2 as pdf
import pdfplumber
import json
w=Path(__file__).resolve().parent
def compact(s):return ''.join(s.split())
def proof(tag):
 file=w/(tag+'.pdf')
 q=pdf.PdfDocument(file)
 target=''.join(json.loads((w/('expectedparas.json' if 'lines' in tag else 'fullparas.json')).read_text('utf8')))
 full=''
 folder=w/tag;folder.mkdir(exist_ok=True)
 preview=Image.new('RGB',(224*5,317*((len(q)+4)//5)),(222,222,222))
 with pdfplumber.open(file) as f:
  for j,page in enumerate(q):
   im=page.render(scale=1.6).to_pil().convert('RGB')
   im.save(folder/f'{j+1}.png')
   preview.paste(im.resize((221,313)),(j%5*224,j//5*317))
   pg=f.pages[j];text=pg.extract_text() or ''
   full+=text
   chars=[ch for ch in pg.chars if ch['text'].strip()]
   if chars:
    assert min(c['x0'] for c in chars)>8 and max(c['x1'] for c in chars)<pg.width-8
    assert min(c['top'] for c in chars)>6 and max(c['bottom'] for c in chars)<pg.height-6
   print(tag,j+1,len(chars),repr(text[:12]),repr(text[-12:]))
 preview.save(w/(tag+'.jpg'),quality=91)
 (w/(tag+'.txt')).write_text(full,'utf8')
 a=compact(target);b=compact(full)
 if a!=b:
  from difflib import SequenceMatcher
  print('text',len(a),len(b))
  if 'lines' in tag:
   for name,lead in [('严格定域，即','一，'),('门内平直，从','二，'),('即使在非惯性运动时','二，'),('门不应记住它的转角','三，')]:
    b=b.replace(lead+name,name)
  if a!=b:
   print('diff',[(a[i:j][:27],b[k:l][:27],a[max(0,i-5):i]) for t,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if t!='equal'][:18])
  else:print('verified text after list labels')
 else: print('complete match')
for arg in sys.argv[1:]:proof(arg)
