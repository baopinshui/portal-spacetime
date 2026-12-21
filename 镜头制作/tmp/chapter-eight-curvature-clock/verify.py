from publish import *
import math,gzip,xml.etree.ElementTree as E
src=(tmp/'chapter-six-intuition/verify.py').read_text('utf-8-sig')
exec(src[src.index('def track_rows'):src.index('before=w/')])
T=4233600000
samples=json.loads((work/'samples.json').read_text())
def hand(fr,y):
    dx=fr[y-79:y+80,730:889].astype(float)
    red,green,blue=dx.transpose(2,0,1)
    v,u=np.mgrid[-79:80,-79:80]
    dist=u*u+v*v
    mark=(red>85)&(red<205)&(red>1.64*green)&(blue<80)&(green>blue)&(dist>24**2)&(dist<65**2)
    assert mark.sum()>35,mark.sum()
    return np.arctan2(u[mark].mean()+.5,-v[mark].mean()-.5)
def error(fr,k):
    ans=[]
    for f,y in [(rate,150),(1.,813)]:
        ref=2*math.pi*(k-clock)*clockrate*f/3600.
        angle=hand(fr,y)
        ans.append(abs(np.angle(np.exp(1j*(angle-ref))))*180/math.pi)
    return ans
def decode():
    proof(preview,end-start)
    args=[ff,'-v','error','-xerror','-i',preview,'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    (work/'refs').mkdir(exist_ok=True)
    errs=[]
    with sp.Popen(args,stdout=sp.PIPE) as proc:
        for k in range(-slide,end-cut):
            fr=np.frombuffer(proc.stdout.read(1920*1080*3),np.uint8).reshape(1080,1920,3)
            if k>=clock+15:errs.append(error(fr,k))
            if k in samples:Image.fromarray(fr).crop((0,0,1920,926)).resize((480,232),Image.Resampling.LANCZOS).save(work/'refs'/f'{k}.png')
        assert not proc.stdout.read(1) and proc.wait()==0
    print('hand angle error incl. compression',np.max(errs,axis=0))
    assert np.max(errs)<2.8
    for a,b,name,_,v in rows:
        proof(export/name,b-a)
        dst=media/name
        if not dst.exists():os.link(export/name,dst)
        assert os.path.samefile(dst,export/name)
def check():
    prior=track_rows(work/'before.prproj')
    after=track_rows(root/'剪辑/传送门.prproj')
    for a,b,name,_,v in rows:
        after.remove(('传送门','VideoClipTrack',str(v),'ClipItems',a*T,b*T))
    assert prior==after
    print('All prior track items match',len(prior))
    imgs=[];diffs=[]
    def file(k):return work/f'pr-{k+cut}.png'
    for k in samples:
        im=Image.open(file(k)).convert('RGB')
        if k>=clock+15:assert max(error(np.asarray(im),k))<3.
        if k>=-slide:
            ref=np.asarray(Image.open(work/'refs'/f'{k}.png')).astype(float)
            diffs.append(abs(ref-np.asarray(im.crop((0,0,1920,926)).resize((480,232),Image.Resampling.LANCZOS))).mean())
        if k in [-25,-11,0,12,24,42,58,132,146,164,217,264]:
            imgs.append(np.asarray(im.resize((480,270),Image.Resampling.LANCZOS)))
    Image.fromarray(np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,len(imgs),3)])).save(work/'check.jpg',quality=94,subsampling=0)
    print('PR maximum MAE',max(diffs));assert max(diffs)<5
    print('Transition start MAE',abs(rgb(file(-25))-rgb(file(-24))).mean())
if __name__=='__main__':
    if '--pr' in sys.argv:check()
    else:decode()

