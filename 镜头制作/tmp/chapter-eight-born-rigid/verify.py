from scene import *
import gzip,xml.etree.ElementTree as E
src=(folder.parent/'chapter-six-intuition/verify.py').read_text('utf-8-sig')
exec(src[src.index('def track_rows'):src.index('before=w/')])
T=4233600000
preview=folder/'匀加速双门_等距描线.mp4'
def centroid(img,x,y,bluept=False):
    r=18
    patch=img[y-r:y+r+1,x-r:x+r+1].astype(float)
    yy,xx=np.mgrid[-r:r+1,-r:r+1]
    if bluept:mask=(patch[:,:,0]<65)&(patch[:,:,1]>160)&(patch[:,:,2]>208)
    else:mask=(patch[:,:,0]>233)&(patch[:,:,1]>162)&(patch[:,:,2]<85)
    assert mask.sum()>310,mask.sum()
    return [x+xx[mask].mean(),y+yy[mask].mean()]
def decode():
    proof(preview,n)
    args=[ff,'-v','error','-xerror','-i',preview,'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    samples=json.loads((folder/'samples.json').read_text())
    (folder/'refs').mkdir(exist_ok=True)
    pos=[]
    with sp.Popen(args,stdout=sp.PIPE) as proc:
        for k in range(n):
            data=proc.stdout.read(W*HH*3)
            fr=np.frombuffer(data,np.uint8).reshape(HH,W,3)
            if 200<=k<=penstop:pos.append(centroid(fr,897,518)+centroid(fr,996,518,True))
            if k in samples:Image.fromarray(fr).crop((0,0,1920,926)).resize((480,232),Image.Resampling.LANCZOS).save(folder/'refs'/f'{k}.png')
        assert not proc.stdout.read(1) and proc.wait()==0
    print('marker min and max centres',np.min(pos,axis=0),np.max(pos,axis=0))
    assert np.max(np.abs(np.array(pos)-[897,518,996,518]))<1.1
    for a,b,name in cuts:
        proof(export/name,b-a)
        dst=media/name
        if not dst.exists():os.link(export/name,dst)
        assert os.path.samefile(dst,export/name)
def check_pr():
    prior=track_rows(folder/'before.prproj')
    after=track_rows(root/'剪辑/传送门.prproj')
    for a,b,name in cuts:
        after.remove(('传送门','VideoClipTrack','0','ClipItems',(start+a)*T,(start+b)*T))
    assert prior==after
    print('Other track boundaries unchanged',len(prior))
    errs=[];imgs=[]
    def file(k):return folder/f'pr-{k+start}.png'
    for k in json.loads((folder/'samples.json').read_text()):
        im=Image.open(file(k)).convert('RGB')
        if 200<=k<=penstop:
            measured=centroid(np.asarray(im),897,518)+centroid(np.asarray(im),996,518,True)
            assert np.max(abs(np.array(measured)-[897,518,996,518]))<1.1
        if k>=0:
            ref=np.asarray(Image.open(folder/'refs'/f'{k}.png')).astype(float)
            pic=np.array(im.crop((0,0,1920,926)).resize((480,232),Image.Resampling.LANCZOS))
            errs.append(abs(ref-pic).mean())
        if k in [-1,0,55,94,133,186,208,225,255,288,305,353,376,393,464]:
            imgs.append(np.array(im.resize((448,252),Image.Resampling.LANCZOS)))
    print('Max PR MAE',max(errs))
    Image.fromarray(np.vstack([np.hstack(imgs[j:j+3]) for j in range(0,len(imgs),3)])).save(folder/'pr.jpg',quality=94,subsampling=0)
    assert max(errs)<5
    for a,b in [(-1,0),(186,187)]:
        d=abs(rgb(file(a))-rgb(file(b))).mean()
        print('seam',a,b,'RGB change',d)
        assert d<1
if __name__=='__main__':
    if '--pr' in sys.argv:check_pr()
    else:decode()
