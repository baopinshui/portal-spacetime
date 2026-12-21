from qa import load,diff,d
from pathlib import Path
from PIL import Image
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
old,new=get(d/'before.prproj'),get(scancap.p)
assert old==new
print('captions:',len(new))
for n in [25535,25565,25635,25740,25800,26114,26115,26293]:
 rendered=load(d/'final'/f'f{n-25535:04d}.jpg')
 program=load(d/f'pr{n}.png')
 error=diff(rendered[:212],program[:212])
 assert max(error)<7,(n,error)
 print(n,error)
err=diff(load(d/'pr25534.png')[:212],load(d/'pr25535.png')[:212])
assert max(err)<4,err
print('PR join:',err)
