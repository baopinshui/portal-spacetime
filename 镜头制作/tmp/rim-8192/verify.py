from pathlib import Path
import sys,json,math
sys.path.insert(0,'tmp/thin-deep-flip')
from qa import load,diff
d=Path('tmp/rim-8192')
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
assert get(scancap.p)==get(d/'before.prproj')
for frame in [26294,26566,26675,26755,26835]:
 a=load(d/f'pr{frame}.png');b=load(d/'delivery'/f'f{frame-26294:04d}.jpg')
 er=diff(a[:211],b[:211]);assert max(er)<7,(frame,er)
 print(frame,er)
from PIL import Image
Image.open(d/'pr26675.png').convert('RGB').resize((800,450),Image.Resampling.LANCZOS).save(d/'07分24秒35帧.jpg',quality=92)

