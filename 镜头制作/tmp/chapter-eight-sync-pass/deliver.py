from camera import *
import os,subprocess as sp,cv2 as cv
from functools import lru_cache
paper=p.parent/'chapter-eight-bound-ray'
sys.path.insert(0,str(paper))
from compose import ff,probe,args,read_frame,h264,details
sys.path.insert(0,str(p.parent/'film-parameter-overlay'))
from make import line_image,orange
old=json.loads((prior/'plan.json').read_text('utf8'))[-1]
folder=root/'剪辑/视频'
names=['交会对时自穿_相机先行入门','口袋空间_沿门列侧移','束缚光路循环展开_回望门列']
plan=[[first+a,first+b,(folder/('第八节_'+name+'.mp4')).as_posix(),(folder/'逐帧无损'/('第八节_'+name+'_场景参数.mov')).as_posix()] for a,b,name in zip(cuts,cuts[1:],names)]
out=p/'out';out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_交会对时自穿与口袋展开_带前镜预览.mp4'
movie=p/'preview.mp4'
lead=42
end=first+N
def staged(i,j):return out/Path(plan[i][2+j]).name
def pic(k):return p/'frames/master'/('%04d.png'%k)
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
    assert sub[-1][2]=='这只是门之间的束缚光路在不断循环展开。'
    return sub
def check():
    print(lines())
    data=json.loads((p/'take.json').read_text('utf8'))
    assert data==[frame(k) for k in range(N)]
    assert timing['meetingFrame']==first+126 and timing['frame']==first
    assert np.max(np.abs(np.array(cam['E'])-data[0]['camera']['E']))<1.e-9
    eye=np.array([f['camera']['state']['q'] for f in data])
    r=np.linalg.norm(eye[:,1:]-A[1:],axis=1)
    assert np.allclose(eye[0],q0) and abs(eye[126,0]-A[0]+.4)<1.e-8
    assert np.all(np.where(eye[:,0]<A[0])[0]==np.arange(118,N))
    assert max(r[np.abs(eye[:,0]-A[0])<.09])<2.
    assert 1.<r[126]<2. and np.min(r)>1.1
    assert np.allclose(bpos(0),B) and np.allclose(bpos(126),A) and np.allclose(bpos(252),2*A-B)
    assert max(abs(shift(k)-10.76) for k in range(252,N))<1.e-10
    assert all(m['clock']==0 for m in scene['mouths']) and data[126]['camera']['coordinateTime']==0
    assert all(o['camera']['state']['ruler']==1. for o in data)
    delta=cv.absdiff(cv.imread(str(pic(0))),cv.imread(str(prior/'frames/master/0502.png'))).mean()
    print('join',delta,'crossing',eye[126],'radius',r[126],'final',eye[-1],bpos(N-1))
    assert delta<.06
    last=data[-1]
    nxt={**scene,'camera':last['camera'],'settings':{**scene['settings'],'fov':last['fov']}}
    (p/'next.json').write_text(json.dumps(nxt,ensure_ascii=False),'utf8')
    (p/'timing.json').write_text(json.dumps(dict(first=first,meetingFrame=first+126,mirrorFrame=first+252,end=end,origin=timing['meet'],nextCoordinateTime=(N-126)/60,finalB=bpos(N-1).tolist()),indent=1),'utf8')
@lru_cache(None)
def base():
    f=read_frame(old[3],first-old[0]-1,False)
    assert not (f[480:,:,3].any() or f[:,384:,3].any())
    return Image.fromarray(f[:540,:384].copy())
def colour(weight):
    return tuple(round(255+(c-255)*weight) for c in orange)
@lru_cache(8)
def legend(vel,opacity,col,clock,top):
    im=base().copy()
    if clock<1:
        band=im.crop((0,441,384,540))
        band.putalpha(band.getchannel('A').point(lambda a:round(a*clock)))
        im.paste(band,(0,441))
    if opacity:
        row=line_image('B 门轴向速率：%.3f m/s'%(vel/1000),col).copy()
        row.putalpha(row.getchannel('A').point(lambda a:round(a*opacity)))
        im.alpha_composite(row,(13,top))
    return im.tobytes()
def fg(k):
    opacity=smooth(k,0,17)*(1-smooth(k,290,318))
    w=1-smooth(k,23,53) if k<230 else 1-smooth(k,252,282)
    return legend(round(speed(k)*1000),opacity,colour(w),1-smooth(k,126,140),477-round(32*smooth(k,136,157)))
def encode(i,alpha):
    a,b=cuts[i:i+2]
    dest=staged(i,alpha)
    if not dest.exists():
        tmp=dest.with_suffix('.working'+dest.suffix)
        cmd=args+['-y']
        if alpha:
            cmd+=['-f','rawvideo','-pix_fmt','rgba','-s','384x540','-framerate','60','-i','pipe:0','-vf','format=argb,pad=1920:1080:0:0:color=black@0,setsar=1','-an','-frames:v',str(b-a),'-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000','-movflags','+faststart']
        else:cmd+=['-f','image2pipe','-framerate','60','-vcodec','png','-threads','4','-i','pipe:0']+h264(b-a,'fast',10)
        with sp.Popen(cmd+[tmp],stdin=sp.PIPE) as enc:
            for k in range(a,b):
                if alpha:enc.stdin.write(fg(k))
                else:
                    t=time.monotonic()
                    while not pic(k).exists():
                        if time.monotonic()-t>100 or 'master error' in Path('render.log').read_text('utf8'):raise RuntimeError('render '+str(k))
                        time.sleep(.3)
                    enc.stdin.write(pic(k).read_bytes())
            enc.stdin.close()
            assert enc.wait()==0
        tmp.rename(dest)
    details(dest,b-a,alpha)
    for k in [a,(a+b)//2,b-1]:
        im=read_frame(dest,k-a,not alpha)
        if alpha:
            assert im[:540,:384].tobytes()==fg(k) and not (im[540:,:,3].any() or im[:,384:,3].any()),k
        else:
            delta=cv.absdiff(cv.imread(str(pic(k)))[:,:,::-1],im).mean()
            print('difference',k,round(delta,3))
            assert delta<4,(k,delta)
if __name__=='__main__':
    check()
    for j in (1,0):
        for i in range(len(plan)):encode(i,j)
