from qa import load,diff,d
from pathlib import Path
from PIL import Image
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
old,new=get(d/'before.prproj'),get(scancap.p)
assert old==new
print('captions:',len(new))
for n in [26294,26409,26557,26672,26708,26739,26835]:
 rendered=load(d/'delivery'/f'f{n-26294:04d}.jpg')
 program=load(d/f'pr{n}.png')
 error=diff(rendered[:212],program[:212])
 assert max(error)<7,(n,error)
 print(n,error)
err=diff(load(d/'pr26293.png')[:212],load(d/'pr26294.png')[:212])
assert max(err)<4,err
print('PR join:',err)

