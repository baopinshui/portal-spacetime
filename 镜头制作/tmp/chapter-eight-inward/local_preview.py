from finish import *
root=here
def pr(k):
    return cv.imread(str(here/f'final-{start+k}.png'))
files={int(f.stem.split('-')[1])-start:f for f in here.glob('final-*.png') if start<=int(f.stem.split('-')[1])}
src=[ff,'-v','error','-xerror','-i',pic,'-i',overlay,'-filter_complex','[0:v]scale=in_color_matrix=bt709:out_range=pc,format=rgb24[orig];[orig][1:v]overlay=format=rgb,format=bgr24','-frames:v','131','-f','rawvideo','-']
def decode(cmd):
    p=sp.Popen(cmd,stdout=sp.PIPE)
    for k in range(131):
        raw=p.stdout.read(1920*1080*3)
        assert len(raw)==1920*1080*3
        yield k,np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
    assert p.wait()==0
# Recover the fixed caption's opacity from the different backgrounds on the
# exported Premiere frames. The second caption and the stills use native frames.
lo,hi=974,1042
def matte():
    x=[];y=[]
    for k,im in decode(src):
        if k in files:
            x.append(im[lo:hi].astype(np.float32));y.append(pr(k)[lo:hi].astype(np.float32))
    x=np.stack(x);y=np.stack(y)
    xm=x.mean((0,3))[:,:,None]
    ym=y.mean((0,3))[:,:,None]
    dx=x-xm
    t=np.clip((dx*(y-ym)).sum((0,3))/np.maximum((dx**2).sum((0,3)),1),0.,1.)[:,:,None]
    bias=np.clip(ym-t*xm,0.,255*(1.-t))
    empty=np.mean(np.abs(x-y),axis=(0,3))<4.5
    t[empty]=1;bias[empty]=0
    print('caption readback',np.mean(abs(t*x+bias-y)),flush=True)
    return t,bias
def frames():
    t,b=matte()
    diff=[]
    for k,raw in decode(src):
        im=raw.copy()
        im[lo:hi]=np.rint(im[lo:hi]*t+b)
        if k in files:
            v=cv.absdiff(im,pr(k));diff.append([v.mean(),v[lo:hi].mean(),v[:400].mean()])
        yield memoryview(im)
    print('differences to PR frames, all, captions, upper',np.max(diff,axis=0),flush=True)
    assert (np.max(diff,axis=0)<[4,5,6]).all()
    a,b=pr(130),pr(724)
    for k in range(131,N):
        yield memoryview(a if k<265 else b)
out=here/'check.mp4'
pipe([ff,'-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-framerate','60','-i','pipe:0']+encode(N,13)+[out],frames())
verify(out,N)
assert not preview.exists()
out.rename(preview)
