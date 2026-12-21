from pathlib import Path
from functools import lru_cache
import os,sys,json,subprocess as sp
import numpy as np
import cv2 as cv
from PIL import Image
p=Path(__file__).resolve().parent
root=p.parents[1]
prior=p.parent/'chapter-eight-shrinking-gate'
sys.path.insert(0,str(p.parent/'chapter-eight-bound-ray'))
from compose import ff,probe,args,read_frame,h264,details
first=145597
cuts=[0,343,556,925,1320,1689]
N=cuts[-1]
end=first+N
old=json.loads((prior/'plan.json').read_text('utf8'))[-1]
assert old[1]==first
folder=root/'剪辑/视频'
names=['暗室桌面推入与两网眼穿门','时变门网格恢复与上半平面度规','双曲空间网格高亮','撤纸回看球面与马鞍面落布','几何阻挫与布面褶皱']
plan=[[first+a,first+b,(folder/('第八节_'+name+'.mp4')).as_posix()] for a,b,name in zip(cuts,cuts[1:],names)]
out=p/'out'
out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_单侧变尺度网格与几何阻挫_带前镜预览.mp4'
movie=p/'preview.mp4';lead=42
def staged(i):return out/Path(plan[i][2]).name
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
    assert sub[-1][2]=='所以它会产生几何阻挫，即使没有任何外力，内部也会存在应力。',sub
    return sub

from grid_paper import page,pullback,frames,ease
sys.path.insert(0,str(root/'剪辑/场景模板/分屏'))
from 分割线 import draw_divider
@lru_cache(1)
def prior():
    # Preserve the previous shot's levels through the extra YUV/RGB round trip.
    cmd=args+['-threads','2','-ss',str(107/60),'-i',old[2],'-frames:v','1',
        '-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=lanczos+accurate_rnd+full_chroma_int',
        '-f','rawvideo','-pix_fmt','rgb24','-']
    bg=Image.frombytes('RGB',(1920,1080),sp.check_output(cmd)).convert('RGBA')
    fg=Image.fromarray(read_frame(old[3],107,False))
    return np.asarray(Image.alpha_composite(bg,fg).convert('RGB'))
def output(k):
    if k>=925:return pullback(k-925)
    new=page(k)
    if k>=43:return new
    shift=round(ease(k,0,43)*1920)
    if shift==0:return prior()
    if shift==1920:return new
    im=Image.fromarray(np.concatenate([prior()[:,shift:],new[:,:shift]],1))
    draw_divider(im,1920-shift,k,exit_frame=43)
    return np.asarray(im)
def encode(i):
    a,b=cuts[i:i+2]
    path=staged(i)
    assert not path.exists()
    tmp=path.with_suffix('.work.mp4')
    cmd=args+['-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','60','-i','pipe:0']+h264(b-a,'fast',10)
    with sp.Popen(cmd+[tmp],stdin=sp.PIPE) as ffproc:
        for k in range(a,b):
            if k>=925:
                import time
                for j in range(500):
                    if (frames/(str(k-925)+'.png')).exists():break
                    time.sleep(.25)
            ffproc.stdin.write(memoryview(np.ascontiguousarray(output(k))))
            if (k-a)%100==0:print('frame',k,flush=True)
        ffproc.stdin.close()
        assert ffproc.wait()==0
    details(tmp,b-a,False)
    tmp.rename(path)
if __name__=='__main__':
    print(lines(),flush=True)
    (p/'plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
    for i in sys.argv[1:]:encode(int(i))
