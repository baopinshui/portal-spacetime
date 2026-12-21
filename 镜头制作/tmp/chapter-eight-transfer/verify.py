from pack import *
import gzip,xml.etree.ElementTree as ET
from collections import Counter
def project_check():
    os.chdir(root)
    sys.path.insert(0,str(tmp/'chapter-six-intuition'))
    from captions import captions
    code=(tmp/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
    exec(code[code.index('def contents'):code.index('def alpha')],globals())
    before=here/'before.prproj';after=media.parent/'传送门.prproj'
    a,b=contents(before),contents(after)
    print('Inserted',list(b-a))
    assert b==a+Counter(video_row(v,l,r,nm) for l,r,nm,_,v in rows)
    ca,cb=captions(before),captions(after)
    assert ca==cb and len(ca)==530
    print('Verified all existing track items, unchanged captions',len(ca))
    os.chdir(here)
def still(k):return np.asarray(Image.open(here/f'pr-{start+k}.png').convert('RGB'))
def panel():
    lst=[-1,0,20,70,186,314,437,520,550,580,602,663]
    photos=[cv2.resize(still(k),(512,288),interpolation=cv2.INTER_AREA) for k in lst]
    Image.fromarray(np.vstack([np.hstack(photos[i:i+3]) for i in range(0,12,3)])).save(here/'成片核对.jpg',quality=95,subsampling=0)
    print('join',cv2.absdiff(still(-1)[:940],still(0)[:940]).mean())
    assert cv2.absdiff(still(-1)[:940],still(0)[:940]).mean()<3
def view():
    first=stream(media/bg,0,end-start)
    second=stream(media/fg,0,n,(1546,872))
    scores=[]
    uv=np.arange(256)
    r=np.s_[104:976,187:1733]
    with encoder(preview,end-start,crf=14) as enc:
        for k,im in enumerate(first):
            if k<n:
                top=next(second)
                u=fade(k)
                if u>0:
                    im=im.copy()
                    if u==1:im[r]=top
                    else:
                        lut=np.rint((linear[:,None]*(1-u)+linear[None,:]*u)**(1/2.4)).astype(np.uint8)
                        im[r]=lut[im[r],top]
            if k in samples:
                photo=still(k)
                d=cv2.absdiff(photo[:946],im[:946])
                scores.append((k,round(float(d.mean()),3),round(float(d[:320].mean()),3)))
            enc.write(im)
        assert next(second,None) is None
    print('PR vs preview frame/MAE/top',scores)
    assert max(max(s[1:]) for s in scores)<4
if __name__=='__main__':
    project_check()
    panel()
    if '--movie' in sys.argv:view()
