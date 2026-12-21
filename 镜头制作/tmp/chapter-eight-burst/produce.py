from burst import *
import json
name='第八节_分镜墙炸开'
preview=here/(name+'_预览.mp4')
slow=here/(name+'_四分之一速.mp4')
newplate=here/(name+'_转场底片.mp4')
short_in=123478
short_out=124101
slow_in=-10
slow_out=65
def verify(path,n):
    probe=ff.with_name('ffprobe.exe')
    st=json.loads(sp.check_output([probe,'-loglevel','error','-of','json','-select_streams','v:0','-show_entries','stream=width,height,nb_frames,avg_frame_rate,pix_fmt,color_space,duration',path]))['streams'][0]
    print(path.name,st,flush=True)
    assert [st[j] for j in ('width','height','nb_frames','avg_frame_rate','color_space')]==[1920,1080,str(n),'60/1','bt709']
@contextmanager
def encode(path,n,crf=13):
    cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','60','-i','pipe:0',
        '-filter_threads','2','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1',
        '-an','-pix_fmt','yuv420p','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','6',
        '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',path]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        try:yield proc.stdin
        finally:proc.stdin.close()
        if proc.wait():raise RuntimeError(path)
    verify(path,n)
def wall(rd,k,im,quarter=False):
    orig=wallFrame(im,k)
    if k<=6:return orig
    if k>=54:return held()
    if quarter:return rd.frame(k,orig,.72,.115)
    return rd.frame(k,orig,2.85,.44)
@lru_cache(None)
def exclamation():
    return still(anchor-edit.question-20,edit.media/edit.punct,True)
def punctuate(pic,k):
    p=exclamation().copy()
    p[:,:,3]=np.rint(p[:,:,3]*(1-release(k)))
    edit.overlay(pic,p,True)
def caption(im,ref):
    # The native caption outline is black. Isolate it from the lower portion of
    # the previous program frame so the two official captions stay intact.
    box=np.s_[981:1044,370:1550]
    ref=ref[box]
    text=np.uint8(ref[:,:,1]>163)
    edge=cv2.dilate(text,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
    weight=cv2.GaussianBlur(edge.astype(np.float32),(5,5),.55)
    weight=np.maximum(text,weight)
    weight[(ref[:,:,1]>15)&(ref[:,:,1]<145)&(cv2.dilate(text,np.ones((3,3),np.uint8))==0)]*=.24
    im[box]=np.rint(im[box]+weight[:,:,None]*(ref.astype(np.float32)-im[box]))
def stepped_title():
    # Play the original five-frame impact and recoil. Shorten just the static hold.
    f=edit.media/edit.chapter
    yield from edit.decode(f,0,37,size,True)
    offset=stamp-11+37
    yield from edit.decode(f,offset,267-offset,size,True)
def gravity(n):
    bg=edit.decode(next1,58,n,size)
    fg=edit.decode(next2,33,n,size,True)
    for layer in fg:
        p=next(bg).copy()
        edit.overlay(p,layer,True)
        yield p
    assert next(bg,None) is None
def regular(rd):
    r=edit.decode(program,short_in-edit.start,anchor-short_in,size)
    v=edit.decode(base,inFrame-edit.start,anchor-inFrame+54,size)
    titles=stepped_title()
    later=gravity(short_out-edit.end)
    # Last program frame contains the native Premiere caption on the exact cut.
    exact=cv2.imdecode(np.fromfile(edit.w/'ref-124029.png',np.uint8),cv2.IMREAD_COLOR)
    t0=perf_counter()
    with encode(preview,short_out-short_in) as dest, encode(newplate,edit.end-inFrame,11) as clear:
        for f in range(short_in,short_out):
            k=f-anchor
            if k<0:ref=next(r)
            if f<inFrame:pic=ref
            elif f<edit.end:
                pic=wall(rd,k,next(v)) if k<54 else backdrop(k)
                clear.write(pic.data)
                pic=pic.copy()
                if k<7:punctuate(pic,k)
                if k<0:caption(pic,ref)
                if stamp<=k<278:edit.overlay(pic,next(titles),True)
                if f>=edit.speech:caption(pic,exact)
            else:
                pic=next(later)
                caption(pic,exact)
            dest.write(pic.data)
            if k in (8,21,32,42,54,95,135,225,300,388):print('render',k,round(perf_counter()-t0,1),flush=True)
    for gen in (v,r,titles,later):assert next(gen,None) is None
def subframe_stamp(pic,k):
    # Re-evaluate the original stamp transform at 240 Hz in the detail view.
    age=k-stamp
    if age<0:return
    if age<5.15:
        src=stamp_source()
        out=pic.astype('f4')
        tmp=np.zeros_like(out)
        for j in range(9):
            t=age+((j+.5)/9.-.5)*.19
            m=cv2.getRotationMatrix2D((989.,505.),0.,8**max(0.,1.-t/5))
            p=cv2.warpAffine(src,m,size)
            alpha=p[:,:,3:]*smooth(0,.75,t)
            tmp+=p[:,:,:3]*alpha+out*(1-alpha)
        pic[:]=np.rint(tmp/9.)
    else:
        u=age-5
        dx=6*np.exp(-u/4.8)*np.sin(1.27*u)
        dy=22*np.exp(-u/5)*np.sin(1.04*u)
        M=np.float32([[1,0,dx],[0,1,dy]])
        p=cv2.warpAffine(stamp_ink(),M,size)
        edit.overlay(pic,p,True)
@lru_cache(None)
def stamp_ink():
    return still(44,edit.media/edit.chapter,True)
@lru_cache(None)
def stamp_source():
    p=stamp_ink().astype('f4')
    p[:,:,3]/=255.
    return p
def detail(rd):
    # The video on each brick retains its source cadence, interpolated between
    # adjacent frames, while all 400 rigid transforms are evaluated at subframes.
    v=edit.decode(base,anchor+slow_in-edit.start,slow_out-slow_in+1,size)
    im=next(v)
    t0=perf_counter()
    with encode(slow,4*(slow_out-slow_in)) as dest:
        for i,im2 in enumerate(v,slow_in):
            for j in range(4):
                w=j/4
                k=i+w
                pic=wall(rd,k,cv2.addWeighted(im,1.-w,im2,w,0),True).copy()
                if k<7:punctuate(pic,k)
                if k>=stamp:subframe_stamp(pic,k)
                dest.write(pic.data)
            im=im2
            if i%10==0:print('slow',i,round(perf_counter()-t0,1),flush=True)
if __name__=='__main__':
    rd=Draw()
    if 'preview' in sys.argv:regular(rd)
    if 'slow' in sys.argv:detail(rd)
