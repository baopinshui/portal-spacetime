from camera import *
import os,subprocess as sp,cv2 as cv,shutil
from PIL import Image
paper=p.parent/'chapter-eight-bound-ray'
sys.path.insert(0,str(paper))
from compose import ff,probe,args,read_frame,h264,details
old=json.loads((paper/'plan.json').read_text('utf8'))[-1]
folder=root/'剪辑/视频'
base='第八节_前出小门逐级增亮_固定机位变焦'
dest=folder/(base+'.mp4')
upper=folder/'逐帧无损'/(base+'_场景参数.mov')
sample=root/'视频输出'/('第八节_前出小门逐级增亮_带前镜预览.mp4')
plan=[[first,end,dest.as_posix(),upper.as_posix()]]
shots=p/'frames/master'
names=[p/dest.name,p/upper.name,p/'preview.mp4']
lead=42
def lines():
    cwd=Path.cwd()
    os.chdir(root)
    try:
        sys.path.insert(0,str(p.parent/'chapter-six-intuition'))
        from captions import captions
        data=captions(root/'剪辑/传送门.prproj')
    finally:os.chdir(cwd)
    text=[r for r in data if first-lead<r[1] and r[0]<end]
    assert text[0][:2]==tuple(old[:2]) and text[1]==(first,end,'同理，我们看向小门时，小门会逐级增亮。')
    return text
def side():
    path=names[1]
    if not path.exists():
        tmp=p/'parameters.mov'
        # The physical settings and orientation have not changed.
        sp.run(args+['-y','-ss',str((old[1]-old[0]-1)/60),'-i',old[3],'-vf','tpad=stop_mode=clone:stop=237,setsar=1','-an','-frames:v',str(n),'-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000','-movflags','+faststart',tmp],check=True)
        tmp.rename(path)
    details(path,n,True)
    mat=read_frame(old[3],261,False)
    for k in (0,n-1):assert np.array_equal(mat,read_frame(path,k,False))
def pic(k):return shots/('%04d.png'%k)
def bench():
    lines()
    assert json.loads((p/'take.json').read_text('utf8'))==trajectory()
    assert cv.absdiff(cv.imread(str(pic(0))),cv.imread(str(prior/'frames/master/1408.png'))).mean()<.05
    im=cv.imread(str(pic(n-1)))
    circles=[]
    mask=cv.inRange(im,(145,0,145),(255,255,255))
    for x,y,a,b,area in cv.connectedComponentsWithStats(mask)[2][1:].tolist():
        if abs(a-b)>max(.08*a,1) or area<5:continue
        if 540<x+a/2<1460 and 496<y+b/2<627:
            circles.append([x+a//2,y+b//2,a,int(im[y+b//2,x+a//2,1])])
    # The coaxial centres project to one line. Reject the small marker balls
    # on either side of each gate, which have the colour of the previous level.
    a,b=sorted(circles,key=lambda t:-t[2])[:2]
    m=(a[1]-b[1])/(a[0]-b[0])
    rings=[r for r in sorted(circles,reverse=True) if abs((r[1]-a[1])-m*(r[0]-a[0]))<1.6]
    print('from near to far: center, diameter, green',rings,flush=True)
    assert len(rings)>=4 and np.all(np.diff([g for x,y,d,g in rings[:4]])>0)
    assert np.all(np.diff([d for x,y,d,g in rings[:4]])<0)
    assert rings[0][1]+rings[0][2]/2<950
    assert rings[-1][0]>300
def body():
    out=names[0]
    if not out.exists():
        tmp=p/'video.mp4'
        with sp.Popen(args+['-y','-f','image2pipe','-framerate','60','-vcodec','png','-threads','4','-i','pipe:0']+h264(n,'fast',10)+[tmp],stdin=sp.PIPE) as enc:
            for i in range(n):
                t=time.monotonic()
                while not pic(i).exists():
                    if time.monotonic()-t>100 or 'master error' in Path('render.log').read_text('utf8'):raise RuntimeError('render '+str(i))
                    time.sleep(.33)
                enc.stdin.write(pic(i).read_bytes())
            enc.stdin.close()
            assert enc.wait()==0
        tmp.rename(out)
    details(out,n,False)
    for k in (0,60,122,175,237):
        a=cv.imread(str(pic(k)))[:,:,::-1]
        b=read_frame(out,k)
        delta=cv.absdiff(a,b).mean()
        assert delta<4,delta
        print(k,'encoded delta',round(delta,3))
def preview():
    cmd=args+['-y','-filter_complex_threads','5']
    for j in range(2):
        f=p/('render%d.ffconcat'%j)
        f.write_text("ffconcat version 1.0\nfile '%s'\nduration %.10f\nfile '%s'\nduration %.10f\n"%(old[2+j],(old[1]-old[0])/60,names[j].as_posix(),n/60),'utf8')
        cmd+=['-threads','4','-f','concat','-safe','0','-i',f]
    cut=old[1]-old[0]-lead
    fl=[f'[0:v]trim=start_frame={cut},settb=1/60,setpts=N,scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24[bg];[1:v]trim=start_frame={cut},settb=1/60,setpts=N,format=rgba[fg];[bg][fg]overlay=format=rgb:shortest=1']
    for a,b,t in lines():
        fl+=["drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,max(0,a-first+lead),b-1-first+lead)]
    fl+=['scale=1920:1080:flags=lanczos+accurate_rnd:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[shot]']
    sp.run(cmd+['-filter_complex',','.join(fl),'-map','[shot]','-r','60']+h264(n+lead,'veryfast',12)[2:]+[names[2]],check=True)
    details(names[2],n+lead,False)
    imgs=[]
    c=cv.VideoCapture(str(names[2]));prev=None;diffs=[]
    for j in range(-lead,n):
        ret,x=c.read()
        assert ret
        if prev is not None:diffs.append(cv.absdiff(prev[:960],x[:960]).mean())
        if j in [-32,-1,0,20,40,58,81,106,139,157,190,237]:imgs.append(cv.resize(x,(480,270),interpolation=cv.INTER_AREA))
        if j==237:cv.imwrite('last.jpg',cv.resize(x,(1280,720),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,97])
        prev=x
    assert not c.read()[0];c.release()
    print('cut',round(diffs[lead-1],3),'max',round(max(diffs),3),'frame',np.argmax(diffs)-lead+1)
    assert diffs[lead-1]<.5 and max(diffs)<13
    cv.imwrite('review.jpg',np.vstack([np.hstack(imgs[k:k+3]) for k in range(0,12,3)]),[cv.IMWRITE_JPEG_QUALITY,96])
def publish():
    lines()
    s=(paper/'install.jsx').read_text('utf-8-sig').replace(paper.name,p.name)
    s=s[:s.index(' var jobs=')]+" var jobs=%s,old=%s,start=%d,end=%d;\n"%(json.dumps(plan,ensure_ascii=False),json.dumps(old,ensure_ascii=False),first,end)+s[s.index(' var ptr='):]
    s=s.replace('jobs.length!==4','jobs.length!==1').replace('jobs[3][1]','jobs[0][1]').replace('138635','139710').replace('===330','===262')
    (p/'install.jsx').write_text(s,'utf-8-sig')
    (p/'plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
    for a,b in zip(names,[dest,upper,sample]):
        if not b.exists():os.link(a,b)
        assert os.path.samefile(a,b)
        print(b)
if __name__=='__main__':
    if 'publish' in sys.argv:publish()
    else:bench();side();body();preview()
