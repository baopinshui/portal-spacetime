from install import *
from replay import linear,tmp
from PIL import Image
import cv2,gzip,xml.etree.ElementTree as ET,os
from collections import Counter
def project_check():
    os.chdir(root)
    sys.path.insert(0,str(tmp/'chapter-six-intuition'))
    from captions import captions
    code=(tmp/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
    exec(code[code.index('def contents'):code.index('def alpha')],globals())
    before=w/'before.prproj';after=media.parent/'传送门.prproj'
    a,b=contents(before),contents(after)
    print('rows',list(a-b),list(b-a))
    assert a-b==Counter([video_row(0,start,end,bg)]) and b-a==Counter([video_row(0,start,end,name)])
    assert captions(before)==captions(after)
    assert str(media/name) in [i.text for i in ET.fromstring(gzip.decompress(after.read_bytes())).iter('ActualMediaFilePath')]
    os.chdir(w)
def still(k):return np.asarray(Image.open(w/f'pr-{start+k}.png').convert('RGB'))
def inspect():
    project_check()
    lst=[20,302,520,545,575,590,611,640,663]
    imgs=[cv2.resize(still(k),(480,270),interpolation=cv2.INTER_AREA) for k in lst]
    Image.fromarray(np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,9,3)])).save(w/'实帧.jpg',quality=96,subsampling=0)
    assert cv2.absdiff(still(-1)[:940],still(0)[:940]).mean()<3
    for k in [134,437,520]:
        prev=np.asarray(Image.open(last/f'pr-{start+k}.png').convert('RGB'))
        assert np.array_equal(prev[112:956,195:1720],still(k)[112:956,195:1720])
    err=[]
    for k,ref in enumerate(stream(preview,0,total-offset),offset):
        if k in samples:err.append((k,cv2.absdiff(ref[:940],still(k)[:940]).mean()))
    print('max preview MAE',max(x[1] for x in err))
    assert max(x[1] for x in err)<4
offset=424
def view():
    first=stream(media/name,offset,total-offset)
    second=stream(media/fg,offset,n-offset,(1546,872))
    r=np.s_[104:976,187:1733]
    with encoder(preview,total-offset,crf=13) as enc:
        for k,im in enumerate(first,offset):
            if k<n:
                top=next(second)
                u=fade(k)
                if u>0:
                    im=im.copy()
                    if u==1:im[r]=top
                    else:
                        lut=np.rint((linear[:,None]*(1-u)+linear[None,:]*u)**(1/2.4)).astype(np.uint8)
                        im[r]=lut[im[r],top]
            enc.write(im)
        assert next(second,None) is None
if __name__=='__main__':
    if '--movie' in sys.argv:view()
    else:inspect()
