from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import numpy as np
d=Path('tmp/portal-3d-metric')
for n,kind,f in [(19702,0,196),(26679,1,385)]:
 bg=Image.open(d/f'src{kind}_{f}.jpg').convert('RGB')
 proof=Image.open(d/f'pr{n}.png').convert('RGB')
 name=['注释_三维门面与门框度规.png','注释_紫黑斜线与束缚测地线.png'][kind]
 overlay=Image.open(Path('剪辑/视频')/name)
 expected=bg.copy();expected.paste(overlay,mask=overlay.getchannel('A'))
 mask=np.asarray(overlay)[:,:,3]>230
 for comp in [expected,bg]:
  print(n,float(np.abs(np.asarray(comp,dtype='float32')-np.asarray(proof,dtype='float32'))[mask].mean()))
 assert np.abs(np.asarray(expected,dtype='float32')-np.asarray(proof,dtype='float32'))[mask].mean()<12
 proof.thumbnail((960,540));proof.save(d/f'proof{n}.jpg',quality=92)
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
assert get(d/'before.prproj')==get(scancap.p)
