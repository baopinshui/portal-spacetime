from pathlib import Path
import sys,os,json,subprocess as sp
import numpy as np, cv2 as cv
from PIL import Image
from functools import lru_cache
from contextlib import contextmanager
p=Path(__file__).resolve().parent
root=p.parents[1]
sys.path.insert(0,str(p.parent/'chapter-eight-title'))
import recap as r
ff=r.ff; probe=ff.with_name('ffprobe.exe')
media=r.media
N=451; cut=160260;end=cut+N
before=media/'第八节_钢块反弹_应力与塑性应变.mp4'
after=media/'第六节_双门复合运动接竖轴翻转.mp4'
hud=media/'v3.3场景参数/102684_第六节_双门复合运动接竖轴翻转_场景参数_4697756b.mov'
left=media/'第六节_和乐回顾地面仰看B门.mp4'
right=media/'第六节_和乐回顾三只圆盘钟.mp4'
mark=media/'逐帧无损/第六节_两种和乐的勾叉与问号.mov'
bg=media/'第九节_钢块反弹叠化到双门翻转.mp4'
tag=media/'逐帧无损/第九节_翻转门回清参数.mov'
fg=media/'第九节_形心参考时钟与和乐双窗回顾.png'
sample=root/'视频输出/第九节_形心参考时钟双窗回顾_带前后镜预览.mp4'
spec=[(0,cut,end,bg),(1,end-20,end,tag),(2,cut,end-4,fg)]
def ease(k,a,b):
    t=min(1,max(0,(k-a)/(b-a)))
    return t*t*t*(10+t*(-15+6*t))
def level(k):return ease(k,6,38)*(1-ease(k,404,445))
def at(src,k,alpha=False,shape=(1920,1080)):
    im,=r.decode(src,k,1,shape,alpha)
    return im
def slides():
    # 28:27:25 is the held comparison, with no interposed glyph.
    key=28*3600+27*60+25
    panes=Image.new('RGBA',(1920,1080))
    for path,begin,x in [(left,99946,487),(right,100554,1433)]:
        rgb=at(path,key-begin,False,(1304,736))[:,:,::-1]
        tile=Image.fromarray(rgb).resize((782,442),Image.Resampling.LANCZOS)
        panes.paste(tile,(x-391,304))
    ticks=at(mark,key-100381,True)
    assert ticks[440:610,895:1025,3].max()==0
    assert ticks[748:822,410:568,3].max()==255 and ticks[740:805,1363:1510,3].max()==255
    panes.alpha_composite(Image.fromarray(cv.cvtColor(ticks,cv.COLOR_BGRA2RGBA)))
    panes.save(p/fg.name)
    return cv.cvtColor(np.asarray(panes),cv.COLOR_RGBA2BGRA)
def blur(pic,sigma):
    if sigma<.26:return pic
    if sigma<4.:return cv.GaussianBlur(pic,(0,0),sigma,borderType=cv.BORDER_REPLICATE)
    small=cv.resize(pic,(960,540),interpolation=cv.INTER_AREA)
    small=cv.GaussianBlur(small,(0,0),sigma/2,borderType=cv.BORDER_REPLICATE)
    return cv.resize(small,(1920,1080),interpolation=cv.INTER_CUBIC)
@lru_cache(1)
def outgoing():
    final=at(before,251)
    clean=cv.imread(str(p/'steel-clean.png'))
    assert np.mean(cv.absdiff(final,clean)[:,550:])<3
    return final,clean,blur(clean,12.9)
def plate(k,incoming):
    f=ease(k,22,162)
    if f<1:
        final,clean,soft=outgoing()
        if k>=32:x=soft
        else:
            a=ease(k,0,17)
            x=blur(cv.addWeighted(final,1-a,clean,a,0),12.9*ease(k,0,32))
        if not f:return x
    y=blur(incoming,(12.+.9*(1-ease(k,173,293)))*(1-ease(k,408,450)))
    return cv.addWeighted(x,1-f,y,f,0) if f<1 else y
def params(frame,k):
    im=np.zeros((1080,1920,4),'u1')
    im[156:616,:600]=frame
    im[156:616,:600,3]=np.rint(frame[:,:,3]*ease(k,431,450))
    return im
def apply(pic,art,opacity=1):
    if opacity<=0:return pic
    if opacity<1:
        art=art.copy()
        art[:,:,3]=np.rint(art[:,:,3]*opacity)
    r.overlay(pic,art,True)
    return pic
@contextmanager
def encoder(dest,alpha=False,proof=False):
    cmd=[ff,'-v','error','-nostdin','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','bgra' if alpha else 'bgr24','-framerate','60','-i','pipe:0','-an','-filter_threads','3']
    if alpha:cmd+=['-vf','setsar=1','-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1','-video_track_timescale','60000']
    else:
        filters=[]
        if proof:
            for a,b,t in json.loads((p/'sub.json').read_text('utf8')):
                filters.append("drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,a-cut+36,b-1-cut+36))
        filters+=['scale='+('1280:720:' if proof else '')+'in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd','setsar=1','format=yuv420p']
        cmd+=['-vf',','.join(filters),'-c:v','libx264','-preset','veryfast' if proof else 'fast','-crf','13' if proof else '10','-threads','6','-g','60','-color_range','tv','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709']
    with sp.Popen(cmd+['-movflags','+faststart',dest],stdin=sp.PIPE) as job:
        try:yield job.stdin
        finally:job.stdin.close()
        assert job.wait()==0
def draft():
    F=slides()
    keys=[0,18,43,94,173,260,391,425,443,450]
    imgs=[]
    for k in keys:
        part=plate(k,at(after,2973-N+k)).copy()
        if k>=431:apply(part,params(at(hud,235-N+k,True,(600,460)),k))
        apply(part,F,level(k))
        imgs.append(cv.resize(part,(480,270),interpolation=cv.INTER_AREA))
    cv.imwrite('draft.jpg',np.vstack([np.hstack(imgs[i:i+2]) for i in range(0,len(imgs),2)]),[cv.IMWRITE_JPEG_QUALITY,96])
def render():
    slides()
    with encoder(p/tag.name,True) as out:
        for k,im in enumerate(r.decode(hud,215,20,(600,460),True),431):
            out.write(params(im,k).data)
    with encoder(p/bg.name) as out:
        for k,im in enumerate(r.decode(after,2973-N,N,(1920,1080))):
            out.write(plate(k,im).data)
            if k%120==0:print('plate',k,flush=True)
    payload={'media':[(j,x,y,f.as_posix()) for j,x,y,f in spec],
             'fades':[[k,round(100*level(k),5)] for k in [0,6,10,14,18,22,26,30,34,38,404,409,414,419,424,429,434,439,443,445,446]]}
    (p/'plan.json').write_text(json.dumps(payload,ensure_ascii=False),'utf8')
if __name__=='__main__':
    if 'draft' in sys.argv:draft()
    if 'render' in sys.argv:render()
