from motion import *
from PIL import Image
from functools import lru_cache
sys.path.insert(0,str(p.parent/'chapter-six-outline-return'))
import film_orbit as cards
cv.setNumThreads(4)
W,H=1920,1080
V1=folder/'第六节_和乐对照顺延至感兴趣.mp4'
V2=folder/'逐帧无损/第六节_和乐勾叉与感兴趣起句问号.mov'
sample=root/'视频输出/第六节_两种和乐顺延与问号_带前后镜预览.mp4'
N=555
def at(src,k,w=1920,h=1080):
    data=sp.check_output([ff,'-loglevel','error','-ss',str(k/60),'-i',src,'-vf','scale=in_color_matrix=bt709:out_range=pc:flags=lanczos+accurate_rnd+full_chroma_int','-pix_fmt','rgb24','-frames:v','1','-f','rawvideo','-'])
    return np.frombuffer(data,np.uint8).reshape(h,w,3)
def resize(im):return np.asarray(Image.fromarray(im).resize((782,442),Image.Resampling.LANCZOS))
def build():
    # Reuse the genuine card images and the original 36 intervening angles.
    early=[resize(at(src,2000,1304,736)) for src in (left,right)]
    raw=resize(np.asarray(Image.open(cards.w/'left.png').convert('RGB')))
    frames=[]
    c=cv.VideoCapture(str(right));c.set(1,273)
    for k in range(273,310):
        ok,v=c.read();assert ok
        frames.append(resize(v[:,:,::-1]))
    c.release()
    assert np.array_equal(frames[0],resize(np.asarray(Image.open(cards.w/'right.png').convert('RGB'))))
    return early,frames,raw
def panes(k,tiles):
    early,frames,raw=tiles
    if k>=462:return [raw,frames[0]]
    f=ease((k-40)/225)
    l=cv.addWeighted(early[0],1-f,raw,f,0)
    t=36*(1-ease((k-315)/147))
    n=int(t);a=t-n
    r=cv.addWeighted(frames[n],1-a,frames[min(n+1,36)],a,0)
    return l,cv.addWeighted(early[1],1-f,r,f,0)
def marks_at(alpha):
    # Keep the tick, cross and glyph independent of the two small windows.
    im=np.array(cards.marks_frame((1,1,0,0)))
    if alpha:
        glyph=np.zeros((1080,1920,3),'u1');cards.glyph_painter(glyph,425,1,cards.center)
        white=np.full_like(glyph,255);cards.glyph_painter(white,425,1,cards.center)
        r,c=slice(446,580),slice(905,1013)
        mask=255.-(white[r,c,0].astype('f4')-glyph[r,c,0])
        im[r,c,:3]=np.clip(np.rint(glyph[r,c].astype('f4')*255/np.maximum(mask[:,:,None],1)),0,255).astype('u1')
        im[r,c,3]=np.uint8(np.rint(mask*alpha))
    return im
@lru_cache(3)
def endframe(n):
    r=cv.imread(str(orb/'half'/f'f{n:04}.png'))
    return cv.GaussianBlur(r,(0,0),6,borderType=cv.BORDER_REPLICATE)
def background(k):
    # Both native shots have identical pose and projection throughout the handoff.
    blend=ease((k-339)/145)
    if k<484:
        r=cv.imread(str(p/'follow'/f'f{k:04}.png'))
        raw=cv.GaussianBlur(r,(0,0),6+.45*(1-ease(k/120)),borderType=cv.BORDER_REPLICATE)
    if k>339:
        t=phase(k);n=int(t);a=t-n
        coming=endframe(n) if not a else cv.addWeighted(endframe(n),1-a,endframe(n+1),a,0)
        raw=coming if k>=484 else cv.addWeighted(raw,1-blend,coming,blend,0)
    return cv.resize(raw,(1920,1080),interpolation=cv.INTER_CUBIC)[:,:,::-1].copy()
def frame(k,tiles):
    a=background(k)
    for x,b in zip((487,1433),panes(k,tiles)):a[304:746,x-391:x+391]=b
    return a
def run():
    tiles=build()
    writers=[]
    for j,file in enumerate([V1,V2]):
        assert not file.exists()
        args=[ff,'-v','error','-y','-nostdin','-f','rawvideo','-s','1920x1080','-r','60','-pix_fmt','rgba' if j else 'rgb24','-i','-','-frames:v',str(N),'-an']
        opt=['-vf','setsar=1','-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000'] if j else ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-crf','10','-preset','fast','-threads','6','-g','60','-color_range','tv','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709']
        writers.append(sp.Popen(args+opt+['-movflags','+faststart',p/file.name],stdin=sp.PIPE))
    try:
        prev=-1
        for k in range(N):
            alpha=ease((k-276)/16)
            if alpha!=prev:layer=marks_at(alpha).tobytes();prev=alpha
            writers[0].stdin.write(memoryview(frame(k,tiles)))
            writers[1].stdin.write(layer)
            if k%80==0:print(k,flush=True)
    finally:
        for wr in writers:wr.stdin.close()
        for wr in writers:assert wr.wait()==0
if __name__=='__main__':run()
