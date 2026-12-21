from pathlib import Path
from functools import lru_cache
import os,sys,json,subprocess as sp
import numpy as np
import cv2 as cv
from PIL import Image
p=Path(__file__).resolve().parent
root=p.parents[1]
prior=p.parent/'chapter-eight-ray-chain'
sys.path.insert(0,str(p.parent/'chapter-eight-bound-ray'))
from compose import ff,probe,args,read_frame,h264,details
first=144512
cuts=[0,291,660]
N=cuts[-1]
end=first+N
old=json.loads((prior/'plan.json').read_text('utf8'))[-1]
assert old[1]==first
folder=root/'剪辑/视频'
names=[('回看Weyl门构造_门列虚化','回看Weyl门构造_结论放大'),('单侧门尺度时变_双门','单侧门尺度时变_构造公式高亮')]
plan=[[first+a,first+b,(folder/('第八节_'+bg+'.mp4')).as_posix(),(folder/'逐帧无损'/('第八节_'+fg+'.mov')).as_posix()] for a,b,(bg,fg) in zip(cuts,cuts[1:],names)]
out=p/'out'
out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_Weyl门构造回看与单侧变尺度_带前镜预览.mp4'
movie=p/'preview.mp4';lead=42
def staged(i,j):return out/Path(plan[i][2+j]).name
cv.setNumThreads(4)
def lines():
    cwd=Path.cwd()
    os.chdir(root)
    try:
        sys.path.insert(0,str(p.parent/'chapter-six-intuition'))
        from captions import captions
        data=captions(root/'剪辑/传送门.prproj')
    finally:os.chdir(cwd)
    sub=[r for r in data if first-lead<r[1] and r[0]<end]
    assert [list(r[:2]) for r in sub]==[r[:2] for r in [old]+plan],sub
    assert [r[2] for r in sub[-2:]]==['现在，回头审视一下我们的Weyl门构造，可以发现，','我们的构造已经自然地实现了门一侧的大小连续变化的时空。'],sub
    return sub

def ease(k,a,b):
    z=min(1.,max(0.,(k-a)/(b-a)))
    return z*z*z*(10+z*(6*z-15))

@lru_cache(None)
def layers():
    still=read_frame(folder/'第八节_时空构造结论_双门停留.mp4',105)
    hud=read_frame(folder/'逐帧无损/第八节_时空构造结论_双门停留_场景参数.mov',105,False)
    art=Image.open(folder/'第八节_不等大非惯性门完整时空构造.png').convert('RGBA')
    assert art.size==(1920,1080)
    panel=Image.alpha_composite(Image.fromarray(hud),art)
    return still,np.asarray(panel),read_frame(old[3],old[1]-old[0]-1,False)

# One transform for the doorway footage, labels, white keyline and typeset material.
# Pixel centres are indexed at integer values by OpenCV.
@lru_cache(2)
def pane(z):
    still,formula,hud=layers()
    if z==1:return still,formula
    s=.50+.50*z
    m=np.array([[s,0,(1-s)*959.5],[0,s,(1-s)*539.5-21*(1-z)]],float)
    # Optical low-pass for small maths glyphs as their subpixel phases change.
    def zoom(a):
        sigma=.54*(s**-2-1)**.5
        if sigma>.25:a=cv.GaussianBlur(a,(7,7),sigma)
        return cv.warpAffine(a,m,(1920,1080),flags=cv.INTER_CUBIC)
    return zoom(still),zoom(formula)

def opening(k):
    z=ease(k,68,256)
    if z==1:return pane(1)
    amount=ease(k,22,55)
    blur=ease(k,0,32)
    strength=1-ease(k,0,14)
    still,form,hud=layers()
    path=p/'frames'/'background'/('%04d.png'%k)
    rgb=Image.open(path).convert('RGB')
    if blur:
        from PIL import ImageFilter
        rgb=rgb.filter(ImageFilter.GaussianBlur(20*blur))
    bg=cv.convertScaleAbs(np.asarray(rgb),alpha=1-.27*blur)
    if amount==0:
        fg=hud.copy()
        fg[:,:,3]=np.rint(hud[:,:,3]*strength).astype('u1')
        return bg,fg
    src,ink=pane(z)
    if amount==1:
        # Composite inside the moving bounds only. Both tracks share the same edge.
        cv.copyTo(src,cv.extractChannel(ink,3),bg)
        return bg,ink
    fg=ink.copy()
    # Source-over fade of the complete plate, including the original 176/255 scrim.
    # Solve for the contribution on V1 beneath the partially faded V2 ink.
    roi=np.s_[249:789,480:1440]
    op=ink[roi][:,:,3].astype('f')/255
    ratio=(amount*(1-op)/(1-amount*op))[:,:,None]
    dest=bg[roi]
    dest[:]=np.rint(dest+(src[roi].astype('f')-dest)*ratio).astype('u1')
    fg[roi][:,:,3]=np.rint(ink[roi][:,:,3]*amount).astype('u1')
    return bg,fg

def output(k):
    if k<cuts[1]:return opening(k)
    from highlights import mark
    bg,ink=pane(1)
    return bg,mark(ink,k-cuts[1])

def encoder(i,j,n):
    path=staged(i,j)
    assert not path.exists(),path
    temp=path.with_suffix('.work'+path.suffix)
    cmd=args+['-y','-f','rawvideo','-pix_fmt','rgba' if j else 'rgb24','-s','1920x1080','-framerate','60','-i','pipe:0']
    cmd+=['-vf','setsar=1','-an','-frames:v',str(n),'-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000','-movflags','+faststart'] if j else h264(n,'fast',10)
    return sp.Popen(cmd+[temp],stdin=sp.PIPE),temp

def encode(i):
    a,b=cuts[i:i+2]
    writers=[encoder(i,j,b-a) for j in range(2)]
    try:
        for k in range(a,b):
            for (wr,tmp),img in zip(writers,output(k)):
                wr.stdin.write(memoryview(np.ascontiguousarray(img)))
            if (k-a)%60==0:print('frame',k,flush=True)
    finally:
        for wr,tmp in writers:wr.stdin.close()
        for wr,tmp in writers:assert wr.wait()==0
    for j,(wr,tmp) in enumerate(writers):
        details(tmp,b-a,j)
        tmp.rename(staged(i,j))
if __name__=='__main__':
    print(lines(),flush=True)
    (p/'plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
    for i in sys.argv[1:]:encode(int(i))
