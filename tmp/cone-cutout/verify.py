from pathlib import Path
import sys, json
sys.path.insert(0,'tmp/thin-deep-flip')
from qa import load,diff
d=Path('tmp/cone-cutout')
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
captions=get(scancap.p)
assert get(d/'before.prproj')==captions
print(len(captions),'captions checked')
for n in [26836,26880,26962,27056,27297,27402,27577]:
 a=load(d/f'pr{n}.png');b=load(d/'delivery'/f'f{n-26836:04d}.jpg')
 er=diff(a[:211],b[:211]);print(n,er);assert max(er)<7,er
from PIL import Image
out=Image.new('RGB',(960,270))
for i,n in enumerate([27056,27402]):
 out.paste(Image.open(d/f'pr{n}.png').resize((480,270),Image.Resampling.LANCZOS),(480*i,0))
out.save(d/'PR预览.jpg',quality=93)
