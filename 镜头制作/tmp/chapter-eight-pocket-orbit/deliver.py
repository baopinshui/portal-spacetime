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
names=['小门进入大门_拉回双门全景','口袋空间的产生_跟进大门','小门对称停稳_口袋内环绕','束缚光路循环展开_环绕回正']
plan=[[first+a,first+b,(folder/('第八节_'+name+'.mp4')).as_posix(),(folder/'逐帧无损'/('第八节_'+name+'_场景参数.mov')).as_posix()] for a,b,name in zip(cuts,cuts[1:],names)]
out=p/'out';out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_小门自穿与口袋内环绕_带前镜预览.mp4'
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
    assert np.allclose(start,data[0]['camera']['state']['q'])
    assert abs(data[0]['fov']-scene['settings']['fov'])<1e-7
    assert np.linalg.norm(bpos(324)-A)<1.e-8
    assert np.linalg.norm(bpos(675)+B-2*A)<1.e-8 and np.array_equal(bpos(675),bpos(N-1))
    positions=np.array([r['camera']['state']['q'] for r in data])
    i,=np.flatnonzero(np.diff(positions[:,0]<A[0]))
    f=(A[0]-positions[i,0])/(positions[i+1,0]-positions[i,0])
    r=np.linalg.norm(mix(positions[i],positions[i+1],f)-A)
    print('enter A',i+f,'radius',r)
    assert r<1.90
    rel=positions[orbit:]-np.array([bpos(k) for k in range(orbit,N)])
    phase=np.unwrap(np.arctan2(rel[:,2],rel[:,0]))
    assert abs(phase[-1]-phase[0]-2*pi)<1e-8 and np.diff(phase).min()>-1.e-8
    assert np.max(np.abs(np.hypot(rel[:,0],rel[:,2])-radius))<1.e-8
    assert np.max(np.abs(rel[:,1]-height))<1.e-8
    assert cv.absdiff(cv.imread(str(pic(0))),cv.imread(str(prior/'frames/master/0237.png'))).mean()<.5
    last=data[-1]
    (p/'next.json').write_text(json.dumps({**scene,'camera':last['camera'],'settings':{**scene['settings'],'fov':last['fov']}},ensure_ascii=False),'utf8')
@lru_cache(None)
def base():
    frame=read_frame(old[3],237,False)
    print('base',Image.fromarray(frame).getbbox())
    assert not (frame[445:,:,3].any() or frame[:,384:,3].any())
    return Image.fromarray(frame[:540,:384].copy())
@lru_cache(164)
def legend(vel,op,emph):
    im=base().copy()
    if op:
        col=tuple(round(255+(x-255)*emph/255.) for x in orange)
        row=line_image('B 门轴向速率：%.3f m/s'%(vel/1000),col).copy()
        row.putalpha(row.getchannel('A').point(lambda a:round(a*op/255.)))
        assert row.width<370
        im.alpha_composite(row,(13,445))
    return im.tobytes()
def fg(k):
    speed=round(1000*v*(1-ease(k,621,675)))
    op=round(255*ease(k,0,17)*(1-ease(k,724,748)))
    emph=round(255*(1-ease(k,17,47) if k<621 else 1-ease(k,675,705)))
    return legend(speed,op,emph)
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
