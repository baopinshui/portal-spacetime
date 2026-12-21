from pathlib import Path
from functools import lru_cache
import os,sys,json,subprocess as sp
import numpy as np
import cv2 as cv
from PIL import Image
p=Path(__file__).resolve().parent
root=p.parents[1]
prior=p.parent/'chapter-eight-curved-cloth'
sys.path.insert(0,str(p.parent/'chapter-eight-bound-ray'))
from compose import ff,probe,args,read_frame,h264,details
first=147286
cuts=[0,304,621]
N=cuts[-1]
end=first+N
old=json.loads((prior/'plan.json').read_text('utf8'))[-1]
assert old[1]==first
folder=root/'剪辑/视频'
names=[('软材料入射与中线转头','软材料入射_应力色标与参数'),('软材料出门后剖面应力','软材料出射_应力色标与参数')]
plan=[[first+a,first+b,(folder/('第八节_'+bg+'.mp4')).as_posix(),(folder/'逐帧无损'/('第八节_'+fg+'.mov')).as_posix()] for a,b,(bg,fg) in zip(cuts,cuts[1:],names)]
out=p/'out'
out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_软材料穿门与剖面应力_带前镜预览.mp4'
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
    assert [r[2] for r in sub[-2:]]==['我们可以用一块不会破损的连续介质展示这一点。','可见其在通过门后，即使恢复平静，内部也携带了应力。'],sub
    return sub

import time
from PIL import ImageDraw,ImageFont,ImageFilter,ImageChops
from motion import ease,folder as cache
sys.path.insert(0,str(p.parent/'film-parameter-overlay'))
from make import line_image,orange
sys.path.insert(0,str(root/'剪辑/场景模板/分屏'))
from 分割线 import draw_divider
white=255,255,255
rig=json.loads((p/'rig.json').read_text('utf-8'))
poses=rig['frames']
@lru_cache(150)
def fasticon(value,slow):
 S=4
 mask=Image.new('L',(260*S,86*S));draw=ImageDraw.Draw(mask)
 for x in (11,46):draw.polygon([(x*S,23*S),((x+35)*S,43*S),(x*S,63*S)],fill=255)
 if slow:
  box=(0,0,92*S,86*S)
  mask.paste(mask.crop(box).transpose(Image.Transpose.FLIP_LEFT_RIGHT),box[:2])
 f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',36*S)
 draw.text((92*S,56*S),'×'+value,font=f,fill=255,anchor='ls')
 mask=mask.resize((260,86),Image.Resampling.LANCZOS)
 rim=mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.65))
 shade=mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3.))
 result=Image.new('RGBA',mask.size,(1,3,13))
 result.putalpha(ImageChops.lighter(rim.point(lambda v:v*.93),shade.point(lambda v:v*.66)))
 face=Image.new('RGBA',mask.size,(255,255,255));face.putalpha(mask)
 result.alpha_composite(face)
 return result

@lru_cache(1)
def colorbar():
 im=Image.new('RGBA',(520,112));p=ImageDraw.Draw(im)
 a=np.array([[.026,.098,.745],[.02,.63,1.],[.14,.91,.70],[1.,.88,.12],[1.,.055,.03]])
 arr=np.stack([np.interp(np.linspace(0,4,433),np.arange(5),x) for x in a.T],axis=1)
 p.rectangle((40,40,480,67),fill=(19,25,28,225))
 p.rectangle((42,42,478,65),fill=(255,255,255,245))
 im.paste(Image.fromarray(np.repeat(np.uint8(255*arr+.5)[None,:,:],20,axis=0)),(44,44))
 def add(txt,x,y):
    glyph=line_image(txt,white)
    im.alpha_composite(glyph,(x-glyph.width//2,y))
 add('von Mises 应力（Pa）',260,1)
 for x,t in zip([44,152,260,368,476],['0','30','120','270','480']):
    p.line((x,64,x,73),fill='black',width=6)
    p.line((x,64,x,73),fill='white',width=2)
    add(t,x,73)
 return im

@lru_cache(1)
def base():
    im=Image.new('RGBA',(536,817))
    im.alpha_composite(colorbar(),(9,20))
    y=165
    for group in [['光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线'],
        ['门对：R≈1.867 m','a=0.09 m  h≈0.0573 m',None,'B 门尺度：×1.000','随身尺度：×1.000'],
        ['方块：连续介质（软材料）','初始边长：0.88 m','密度 ρ：1000 kg/m³','平衡剪切模量 μ：180 Pa','黏弹支路 μᵥ：100 Pa','松弛时间 τ：0.4 s'],
        ['初速：3 m/s','方向：法向入射']]:
        for line in group:
            if line:im.alpha_composite(line_image(line,white),(13,y))
            y+=32
        y+=8
    return im
levels=[round(1000*o['scale']) for o in poses]
def labels(k):
    im=Image.new('RGBA',(1920,1080))
    shift=round(1920*(1-ease(k,0,43)))
    if shift>=1920:return np.asarray(im)
    im.alpha_composite(base(),(-shift,0))
    emph=levels[k]!=levels[max(0,k-30)]
    text='A 门尺度：×%.3f（R≈%.3f m）'%(poses[k]['scale'],rig['R']*poses[k]['scale'])
    im.alpha_composite(line_image(text,orange if emph else white),(13-shift,365))
    rate=poses[k]['rate']
    alpha=ease(k,32,50)*(1-ease(k,606,620))*ease(abs(rate-1),0,.09)
    if alpha>0:
        icon=fasticon('%.2f'%rate,rate<1).copy()
        icon.putalpha(icon.getchannel('A').point(lambda a:round(a*alpha)))
        im.alpha_composite(icon,(1680-shift,9))
    return np.asarray(im)
@lru_cache(1)
def desk():
    cmd=args+['-threads','2','-ss',str(368/60),'-i',old[2],'-frames:v','1',
        '-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=lanczos+accurate_rnd+full_chroma_int',
        '-f','rawvideo','-pix_fmt','rgb24','-']
    return np.frombuffer(sp.check_output(cmd),np.uint8).reshape(1080,1920,3)
def background(k,src='final'):
    edge=round(1920*ease(k,0,43))
    if edge==0:return desk()
    path=cache/src/(str(k)+'.png')
    if src=='final':
        for j in range(900):
            if path.exists():break
            time.sleep(.25)
    with Image.open(path) as f:
        if src=='final':assert f.size==(1920,1080)
        frame=np.array(f.convert('RGB').resize((1920,1080)))
    if edge==1920:return frame
    shot=Image.fromarray(np.hstack((frame[:,1920-edge:],desk()[:,:1920-edge])))
    draw_divider(shot,edge,k,exit_frame=43)
    return np.asarray(shot)
def output(k):
    return background(k),labels(k)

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
