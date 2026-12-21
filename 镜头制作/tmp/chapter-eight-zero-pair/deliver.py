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
names=['就近选取零级门对_环绕接续','零级门对_随身钟归一','零级门对_交会对时初态']
plan=[[first+a,first+b,(folder/('第八节_'+name+'.mp4')).as_posix(),(folder/'逐帧无损'/('第八节_'+name+'_场景参数.mov')).as_posix()] for a,b,name in zip(cuts,cuts[1:],names)]
out=p/'out';out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_零级门对归一与对时_带前镜预览.mp4'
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
    assert [list(r[:2]) for r in sub]==[[140848,141132]]+[r[:2] for r in plan[1:]],sub
    assert sub[-1][2]=='使其在穿过瞬间时钟一致。'
    return sub
def check():
    print(lines())
    data=json.loads((p/'take.json').read_text('utf8'))
    assert data==[frame(k) for k in range(N)]
    assert np.max(np.abs(np.array(cam['E'])-data[0]['camera']['E']))<1.e-9
    eye=np.array([f['camera']['state']['q'] for f in data])
    assert np.all(eye[:,0]>A[0]+.09)
    assert np.min(np.linalg.norm(eye[:,1:]-M[1:],axis=1))>1.09
    assert np.min(np.linalg.norm(q0-B))>1.
    assert np.allclose(eye[-1],eye[-95])
    assert all(f['camera']['coordinateTime']/C<f['retime'][0] for f in data)
    assert max(np.diff([f['lag'] for f in data]))<1e-9
    assert data[-1]['camera']['state']['ruler']==1. and data[0]['camera']['state']['ruler']==.5
    assert data[-1]['lag']==0. and data[-1]['fixed']==meet
    assert cv.absdiff(cv.imread(str(pic(0))),cv.imread(str(prior/'frames/master/0857.png'))).mean()<.06
    last=data[-1]
    mouths=[{**m,'clock':-C*last['fixed']} for m in scene['mouths']]
    assert (meet*C+mouths[0]['clock'])*.5-mouths[1]['clock']==meet*C
    nxt={**scene,'camera':last['camera'],'settings':{**scene['settings'],'fov':last['fov']},'mouths':mouths}
    (p/'next.json').write_text(json.dumps(nxt,ensure_ascii=False),'utf8')
    (p/'timing.json').write_text(json.dumps(dict(launch=launch,meet=meet,seconds=duration,frame=end,meetingFrame=end+126,retime=last['retime'],fixed=meet),indent=1),'utf8')
    print('origin/time',q0,t0,'end/time',eye[-1],loc(N-1),'launch/meet',launch,meet)
@lru_cache(None)
def base():
    f=read_frame(old[3],first-old[0]-1,False)
    assert not (f[445:,:,3].any() or f[:,384:,3].any())
    im=Image.fromarray(f[:540,:384].copy())
    im.paste((0,0,0,0),(0,401,384,540))
    return im
def colour(weight):
    return tuple(round(255+(c-255)*weight) for c in orange)
def fg(k):
    im=base().copy()
    scale=ruler(k)
    weight=1-smooth(k,0,30) if k<67 else 1-smooth(k,239,269)
    im.alpha_composite(line_image('随身尺度：×%.3f'%scale,colour(weight)),(13,405))
    if k>=65:
        lag=setting(k)['lag']
        show=smooth(k,65,82)
        color=colour(1-smooth(k,82,112) if k<134 else 1-smooth(k,474,502))
        row=line_image('交会时差：%.3f s'%lag,color).copy()
        row.putalpha(row.getchannel('A').point(lambda a:round(a*show)))
        im.alpha_composite(row,(13,445))
    return im.tobytes()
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
