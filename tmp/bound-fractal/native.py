from pathlib import Path
import sys
sys.path.insert(0,'tmp/thin-deep-flip')
from qa import load,diff
d=Path('tmp/bound-fractal')
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
assert get(d/'before.prproj')==get(scancap.p)
for n in [27088,27182,27289,27320,27351,27453,27577]:
 a=load(d/f'pr{n}.png');b=load(d/'delivery'/f'f{n-27088:04d}.jpg')
 error=diff(a[:211],b[:211]);assert max(error)<7,error
 print(n,error)


