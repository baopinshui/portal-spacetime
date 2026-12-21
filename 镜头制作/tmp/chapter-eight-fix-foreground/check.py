from repair import *
from collections import Counter
import gzip,xml.etree.ElementTree as ET
sys.path.insert(0,str(here.parent/'chapter-six-intuition'))
from captions import captions
code=(here.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
exec(code[code.index('def contents'):code.index('def alpha')])
prior=here/'修复前景接缝前.prproj'
project=media.parent/'传送门.prproj'
before,after=contents(prior),contents(project)
print('original',str(before-after)[:300],'replacement',str(after-before)[:300])
assert before-after==Counter([video_row(2,join,join+count,old.name)])
assert after-before==Counter([video_row(2,join,join+count,new.name)])
assert captions(prior)==captions(project)
assert str(new) in [i.text for i in ET.fromstring(gzip.decompress(project.read_bytes())).iter('ActualMediaFilePath')]
assert len(list(here.glob('after-*.png')))==18
sheet('after',[124273,124274,124275,124276,124285,124299,124314,124321],'接缝核对.jpg')
diff('after')
for f in [124029,124190,124273,124274,124275,124276,124285,124292,124299,124314,124320,124321]:
    err=cv2.absdiff(read('before',f),read('after',f))
    print(f,'changed',int((err.max(2)>0).sum()),'outside window max',err[:,0:180].max())
    if not join<=f<join+count:assert err.max()==0
    assert err[:100].max()==0 and err[980:].max()==0
r=np.s_[280:820,891:1029,:]
def mag(tag,f):
    return cv2.absdiff(read(tag,f)[r],read(tag,f-1)[r]).mean()
print('center before/after',[round(float(mag(tag,join)),3) for tag in ('before','after')])
assert mag('after',join)<mag('before',join)*.55
print('passed')

