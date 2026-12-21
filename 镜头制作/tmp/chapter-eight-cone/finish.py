from studio import *
from contextlib import contextmanager
import numpy as np,cv2
cv2.setNumThreads(2)
rows=[[124272,124615,'第八节_方块淡出与锥形孔显现_圆弧折纸.mp4'],[124615,124906,'第八节_锥形孔环绕与梯形展开_圆弧折纸.mp4'],[124906,125171,'第八节_等大穿门与俯视纸面.mp4']]
@contextmanager
def encoder(name,crf=13):
    params=['-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','8','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',name]
    p=sp.Popen([ff,'-v','error','-y',*params],stdin=sp.PIPE)
    try:yield p.stdin
    finally:
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError('encoder failure')
def proof(name,n):
    streams=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams',name]))['streams']
    assert len(streams)==1
    v=streams[0]
    assert [v[k] for k in ('width','height','avg_frame_rate','nb_frames','color_space','pix_fmt')]==[1920,1080,'60/1',str(n),'bt709','yuv420p']
    print(name.name,n,'frames',name.stat().st_size,flush=True)
def still(name):
    im=cv2.imdecode(np.fromfile(name,np.uint8),1)
    assert im.shape==(1080,1920,3),name
    return im
def read_frame(k):
    return still(d/('continuous' if k<248 else 'stock' if k<=290 else 'frames')/f'{k}.png')
def ease(k,a,b):
    t=min(1,max(0,(k-a)/(b-a)))
    return t*t*t*(10+t*(-15+6*t))
def focus(im,t):
    if t>=1:return im
    sigma=19*(1-t)
    if sigma>6:
        low=cv2.resize(im,(640,360),interpolation=cv2.INTER_AREA)
        im=cv2.resize(cv2.GaussianBlur(low,(0,0),sigma/3),(1920,1080),interpolation=cv2.INTER_LINEAR)
    elif sigma>.16:im=cv2.GaussianBlur(im,(0,0),sigma)
    return cv2.convertScaleAbs(im,alpha=.73+.27*t)
def first(file):
    return np.frombuffer(sp.check_output([ff,'-v','error','-i',file,'-frames:v','1','-vf','scale=in_range=tv:in_color_matrix=bt709:out_range=pc,format=bgr24','-f','rawvideo','-']),np.uint8).reshape((1080,1920,3))
def prep(k):
    if k<-56:
        t=ease(k,-210,-62)
        if t==0:return bg
        if t==1:return blurred
        return cv2.addWeighted(bg,1-t,blurred,t,0)
    frame=read_frame(k)
    if k<0:return focus(frame,ease(k,-46,-2))
    if 263<=k<=514:
        bad=cv2.countNonZero(cv2.inRange(frame,(244,0,244),(255,12,255)))
        assert not bad,(k,bad)
    if k>545:
        t=ease(k,545,555)
        frame=cv2.addWeighted(frame,1-t,adjoin,t,0)
    return frame
if __name__=='__main__':
    bg=first(media/'第八节_不可能的_延续答案桌面.mp4')
    blurred=focus(read_frame(-56),0)
    adjoin=still(d.parent/'chapter-eight-comoving-desk/desk/222.png')
    for a,b,n in rows:
        if not (d/n).exists():
            with encoder(d/('draft_'+n)) as stream:
                for k in range(a-124615,b-124615):
                    stream.write(memoryview(prep(k)))
            proof(d/('draft_'+n),b-a)
            (d/('draft_'+n)).rename(d/n)
        proof(d/n,b-a)
    for a,b,n in rows:
        if not (media/n).exists():os.link(d/n,media/n)
        assert os.path.samefile(d/n,media/n)
    (d/'paperrows.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print('published')
