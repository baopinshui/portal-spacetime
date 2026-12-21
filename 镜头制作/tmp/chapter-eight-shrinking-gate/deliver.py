from pathlib import Path
from functools import lru_cache
import os,sys,json,subprocess as sp
import numpy as np
import cv2 as cv
from PIL import Image
p=Path(__file__).resolve().parent
root=p.parents[1]
prior=p.parent/'chapter-eight-weyl-recall'
sys.path.insert(0,str(p.parent/'chapter-eight-bound-ray'))
from compose import ff,probe,args,read_frame,h264,details
first=145172
cuts=[0,317,425]
N=cuts[-1]
end=first+N
old=json.loads((prior/'plan.json').read_text('utf8'))[-1]
assert old[1]==first
folder=root/'剪辑/视频'
names=[('方块进入收缩大门_小门渐粗打码','方块进入收缩大门_公式退场与参数'),('小门出口悬念_马赛克','小门出口悬念_问号与参数')]
plan=[[first+a,first+b,(folder/('第八节_'+bg+'.mp4')).as_posix(),(folder/'逐帧无损'/('第八节_'+fg+'.mov')).as_posix()] for a,b,(bg,fg) in zip(cuts,cuts[1:],names)]
out=p/'out'
out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_方块进入收缩大门与小门打码_带前镜预览.mp4'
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
    assert [r[2] for r in sub[-2:]]==['那如果我们让一个物体在穿过门时，门正在改变大小，','会发生什么呢？'],sub
    return sub

import motion as m
from motion import ease,timeline
from PIL import ImageDraw,ImageFont
sys.path.insert(0,str(p.parent/'film-parameter-overlay'))
from make import line_image,orange
white=255,255,255
def rgb(path):
    with Image.open(path) as f:return np.asarray(f.convert('RGB'))
@lru_cache(None)
def prior_layers():
    return (read_frame(old[2],368),read_frame(old[3],368,False),
        read_frame(folder/'逐帧无损'/'第八节_时空构造结论_双门停留_场景参数.mov',105,False))
def source(k):
    if k<=10:return prior_layers()[0]
    return rgb(m.path('master' if k<=278 else 'brake',min(k,316)))

# Isolate B by rendering the same rays without the portals. Keep the two small
# markers and the floating B sharp. The camera finishes its crane on frame 218.
scope=np.s_[300:806,1152:1696]
@lru_cache(None)
def maskdata():
    empty=rgb(m.path('clear',230))[scope].copy()
    clean=source(230)[scope]
    delta=cv.absdiff(empty,clean).max(2)
    n,l,stats,centers=cv.connectedComponentsWithStats((delta>1).astype(np.uint8))
    j=l[572-300,1411-1152]
    assert 49000<stats[j,-1]<52000
    inside=(l==j)
    support=cv.dilate(inside.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
    stay=(~support)&(delta>1)
    center=np.rint(centers[j]+[1152,300]).astype(int)
    print('disc',stats[j],center,flush=True)
    return empty,support,stay,center

def pixelate(k,image):
    block=1+int(np.floor(.5+73*ease(k,230,316)))
    if block==1:return image
    empty,mask,stay,center=maskdata()
    # The historical effect downsampled RGBA in the full-frame grid then
    # expanded with nearest-neighbour sampling. Preserve fractional edge cells.
    small=(round(1920/block),round(1080/block))
    roi=image[scope]
    mat=np.zeros((1080,1920,4),np.uint8)
    tile=mat[scope]
    tile[mask,:3]=roi[mask]
    tile[mask,3]=255
    av=cv.resize(mat,small,interpolation=cv.INTER_AREA)
    px=cv.resize(av,(1920,1080),interpolation=cv.INTER_NEAREST_EXACT)[scope]
    result=image.copy()
    fg=px[:,:,:3].astype(np.float32)
    res=fg+empty*(1-px[:,:,3:].astype(np.float32)/255)
    res[stay]=roi[stay]
    result[scope]=np.rint(res).clip(0,255).astype('u1')
    return result

@lru_cache(None)
def question():
    # Arial Bold. The earlier canvas used a 305 px em and a 12 px centred stroke.
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',1220)
    img=Image.new('RGBA',(1450,1450))
    pen=ImageDraw.Draw(img)
    pen.text((725,725),'?',anchor='mm',font=font,stroke_width=24,stroke_fill='#182029',fill='white')
    return img.crop(img.getbbox())
def marker(out,k):
    a=ease(k,317,355)
    if not a:return
    img=question()
    x,y=maskdata()[-1]
    b=(.91+.09*a)*220/1220
    ink=img.resize((round(img.width*b),round(img.height*b)),Image.Resampling.LANCZOS)
    ink.putalpha(ink.getchannel('A').point(lambda v:round(v*a)))
    out.alpha_composite(ink,(int(x)-ink.width//2,int(y)-ink.height//2))

def labels(k):
    _,art,hud=prior_layers()
    if k<=32:
        # Crossfade in premultiplied space so the old dimmed HUD is not doubled.
        a=ease(k,0,32)
        if a==0:return art
        if a==1:return hud
        return np.asarray(Image.blend(Image.fromarray(art).convert('RGBa'),Image.fromarray(hud).convert('RGBa'),a).convert('RGBA'))
    out=Image.new('RGBA',(1920,1080))
    def add(s,y,color,amount=1):
        if amount<=0:return
        a=line_image(s,color)
        if amount<1:
            a=a.copy();a.putalpha(a.getchannel('A').point(lambda x:round(x*amount)))
        out.alpha_composite(a,(13,165+y))
    gap=round(32*ease(k,140,174))
    out.alpha_composite(Image.fromarray(hud[:362,:386]),(0,0))
    out.alpha_composite(Image.fromarray(hud[362:451,:386]),(0,362+gap))
    v=m.unit(timeline(k))
    txt='A 门尺度：×%.3f（R=%.3f m）'%(v,2*v)
    # Keep the field widths fixed through both stationary and changing radii.
    add(txt,200,orange if 216<k<345 else white,ease(k,167,189))
    add('方块：尘埃',280+gap,orange if k<87 else white,ease(k,38,71))
    marker(out,k)
    return np.asarray(out)

@lru_cache(1)
def finalBG():return pixelate(316,source(316))
def output(k):
    return (pixelate(k,source(k)) if k<316 else finalBG()),labels(k)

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
