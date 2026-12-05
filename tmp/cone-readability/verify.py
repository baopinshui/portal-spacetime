from pathlib import Path
import sys, json
sys.path.insert(0,'tmp/thin-deep-flip')
from qa import load,diff
d=Path('tmp/cone-readability')
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
captions=get(scancap.p)
assert get(d/'before.prproj')==captions
print(len(captions),'captions checked')
for n in [26836,27043,27071,27188,27235,27236,27463,27712,27947]:
 a=load(d/f'pr{n}.png');b=load(d/'delivery'/f'f{n-26836:04d}.jpg')
 er=diff(a[:211],b[:211]);print(n,er);assert max(er)<7,er
