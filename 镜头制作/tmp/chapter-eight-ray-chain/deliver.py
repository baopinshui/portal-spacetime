from camera import *
import os,subprocess as sp,cv2 as cv
from functools import lru_cache
paper=p.parent/'chapter-eight-bound-ray'
sys.path.insert(0,str(paper))
from compose import ff,probe,args,read_frame,h264,details
sys.path.insert(0,str(p.parent/'film-parameter-overlay'))
from make import line_image,orange
from PIL import ImageDraw,ImageFont,ImageFilter,ImageChops
zero=p.parent/'chapter-eight-zero-pair'
previous=json.loads((prior/'plan.json').read_text('utf8'))
old=previous[-1][:];old[0]+=480;old[1]+=480
folder=root/'剪辑/视频'
names=['快退重设交会时差_跟进大门','单侧反传送门列_向远处延伸']
plan=[[first+a,first+b,(folder/('第八节_'+name+'.mp4')).as_posix(),(folder/'逐帧无损'/('第八节_'+name+'_场景参数.mov')).as_posix()] for a,b,name in zip(cuts,cuts[1:],names)]
out=p/'out';out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_快退配钟与单侧反传送门列_带前镜预览.mp4'
movie=p/'preview.mp4'; lead=42
def staged(i,j):return out/Path(plan[i][2+j]).name
cv.setNumThreads(3)
def previous_path(i):
 if i<=0:return zero/'frames/master/0502.png'
 f=i-1
 if f<=126:return sync/'frames/master'/('%04d.png'%f)
 if f<252:return prior/'recut'/('%04d.png'%(f-769))
 return prior/'frames/master'/('%04d.png'%(f-769))
def plate(k):
 if k>=142:return pic('turn' if 175<=k<248 else 'master',k)
 if k>=128:return pic('master',112)
 if k>=100 and k<=112:return previous_path(0)
 dest=p/'rewind'/('%04d.png'%k)
 if dest.exists():return dest
 dest.parent.mkdir(exist_ok=True)
 if k<100:
    pos,rate=rewind(k)
    if k==0:return previous_path(1854)
    # A short shutter, sampled from the existing supersampled V1 only.
    weights={}
    for j,w in zip((-2,-1,0,1,2),(1,2,3,2,1)):
        n=round(pos+j*.094*rate)
        weights[n]=weights.get(n,0)+w
    if len(weights)==1:return previous_path(next(iter(weights)))
    acc=np.zeros((1080,1920,3),np.uint16)
    for n,w in weights.items():
        img=cv.imread(str(previous_path(n)))
        assert img is not None,n
        cv.scaleAdd(img.astype(np.uint16),w,acc,dst=acc)
    a=cv.convertScaleAbs(acc,alpha=1/9)
 else:
    x=smooth(k,112,128)
    a=cv.addWeighted(cv.imread(str(previous_path(0))),1-x,cv.imread(str(pic('master',112))),x,0.)
 assert cv.imwrite(str(dest),a,[cv.IMWRITE_PNG_COMPRESSION,2])
 return dest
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
    assert sub[-1][2]=='还是可以构造出一个射线般不断延伸的反传送门列的。'
    return sub
def check():
 print(lines())
 assert old[1]==first and first-1854==142050
 assert abs(epochA(delay))<1.e-12 and delay-2.1>growth+span
 assert abs(offset(0))<1.e-12 and abs(offset(2.1)-sep)<1.e-12
 for t in np.linspace(-2.1,60,301):
    assert abs(epochA(t+delay)-t)<1.e-10 and radius(t+delay)==2
 master=json.loads((p/'master.json').read_text('utf8'))
 master.update(json.loads((p/'turn.json').read_text('utf8')))
 assert master=={str(k):frame(k) for k in [112]+list(range(142,N))}
 (p/'final.json').write_text(json.dumps(master,separators=(',',':')),'utf8')
 x=np.array([rewind(k)[0] for k in range(101)])
 assert np.all(np.diff(x)<=0) and x[0]==1854 and x[-1]==0
 assert all(previous_path(i).exists() for i in range(1855))
 times=np.array([exposure(k)[0] for k in range(N)])
 assert np.all(np.diff(times[141:])>0.) and abs(times[-1]-60)<1e-9
 xyz=[]
 for k in range(142,N):
    v=frame(k);s,x,r,ta=v['motion'];q=np.array(v['camera']['state']['q'])
    assert abs(x-A[0])>.09+.045*r
    assert np.linalg.norm(q[1:]-A[1:])>1.5
    if abs(q[0]-A[0])<.09:assert np.linalg.norm(q[1:]-A[1:])<2
    q[0]-=v['level']*sep
    xyz.append(q)
    assert abs((exposure(k+.001)[0]-exposure(k-.001)[0])*30000-v['rate'])<2.e-5 or k==142
 assert np.max(np.linalg.norm(np.diff(xyz,axis=0),axis=1))<.4
 print('crossings',np.searchsorted(times,np.arange(4)*delay),'speed',max(exposure(k)[1] for k in range(N)))
 last=frame(N-1)
 (p/'next.json').write_text(json.dumps({**scene,'camera':last['camera'],'settings':{**scene['settings'],'fov':last['fov']},'development':{key:last[key] for key in ['motion','level','time','rate']}},ensure_ascii=False),'utf8')
 (p/'plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
@lru_cache(None)
def hud():
 a=read_frame(previous[-1][3],316,False)
 b=read_frame(json.loads((zero/'plan.json').read_text('utf8'))[-1][3],172,False)
 assert np.array_equal(a[:360],b[:360])
 assert not a[540:,:,3].any() and not b[540:,:,3].any()
 return Image.fromarray(a[:540,:384]),Image.fromarray(b[:540,:384])
def colour(w):return tuple(round(255+(c-255)*w) for c in orange)
@lru_cache(150)
def fasticon(value,back):
 S=4
 mask=Image.new('L',(260*S,86*S));draw=ImageDraw.Draw(mask)
 for j in (11,46):
  x=j+35*int(back);w=-35 if back else 35
  draw.polygon([(x*S,23*S),((x+w)*S,43*S),(x*S,63*S)],fill=255)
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
def opacity(img,w):
 if w>=1:return img
 out=img.copy()
 out.putalpha(img.getchannel('A').point(lambda a:round(a*w)))
 return out
def fg(k):
 past,ready=hud()
 im=Image.new('RGBA',(1920,540))
 im.paste(ready.crop((0,0,384,363)),(0,0))
 if k<112:
    if k<9:im.paste(opacity(past.crop((0,363,384,540)),1-smooth(k,0,9)),(0,363))
    if k>89:im.paste(opacity(ready.crop((0,363,384,540)),smooth(k,89,101)),(0,363))
 else:
    im.paste(ready.crop((0,363,384,442)),(0,363))
    if k<200:
        a=-delay*smooth(k,112,128)
        label='交会时差：%.3f s'%a if a else '交会时差：0.000 s'
        row=line_image(label,colour(smooth(k,112,115)*(1-smooth(k,149,180))))
        im.alpha_composite(opacity(row,1-smooth(k,182,200)),(13,445))
    t,rate=exposure(k)
    if 141<k<264:
        vel=speed(126+60*t)
        w=1-smooth(k,149,179) if k<215 else 1-smooth(k,223,253)
        row=line_image('B 门轴向速率：%.3f m/s'%vel,colour(w))
        im.alpha_composite(opacity(row,smooth(k,142,156)*(1-smooth(k,240,264))),(13,477-round(32*smooth(k,191,212))))
    if t>growth:
        im.paste((0,0,0,0),(0,363,384,401))
        R=radius(t)
        s='B 门尺度：×%.3f（R=%.3f m）'%(R/2,R) if R<2 else 'B 门尺度：×1（R=2 m）'
        row=line_image(s,colour(1-smooth(k,354,384)))
        im.alpha_composite(row,(13,365))
 if k<100:
    a=smooth(k,0,10)*(1-smooth(k,88,98))
    rate=rewind(k)[1]
 elif k>141:
    a=smooth(k,141,151)*(1-smooth(k,583,600))
    rate=exposure(k)[1]
 else:a=0
 if a>0:im.paste(opacity(fasticon('%.2f'%rate,k<100),a),(1680,9))
 return im.tobytes()
def encode(i,alpha):
    a,b=cuts[i:i+2]
    dest=staged(i,alpha)
    if not dest.exists():
        tmp=dest.with_suffix('.working'+dest.suffix)
        cmd=args+['-y']
        if alpha:
            cmd+=['-f','rawvideo','-pix_fmt','rgba','-s','1920x540','-framerate','60','-i','pipe:0','-vf','format=argb,pad=1920:1080:0:0:color=black@0,setsar=1','-an','-frames:v',str(b-a),'-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000','-movflags','+faststart']
        else:cmd+=['-f','image2pipe','-framerate','60','-vcodec','png','-threads','4','-i','pipe:0']+h264(b-a,'fast',10)
        with sp.Popen(cmd+[tmp],stdin=sp.PIPE) as enc:
            for k in range(a,b):
                if alpha:enc.stdin.write(fg(k))
                else:
                    t=time.monotonic()
                    while k>=142 and not pic("master",k).exists():
                        if time.monotonic()-t>100 or 'master error' in Path('render.log').read_text('utf8'):raise RuntimeError('render '+str(k))
                        time.sleep(.3)
                    enc.stdin.write(plate(k).read_bytes())
            enc.stdin.close()
            assert enc.wait()==0
        tmp.rename(dest)
    details(dest,b-a,alpha)
    for k in [a,(a+b)//2,b-1]:
        im=read_frame(dest,k-a,not alpha)
        if alpha:
            assert im[:540].tobytes()==fg(k) and not im[540:,:,3].any(),k
        else:
            delta=cv.absdiff(cv.imread(str(plate(k)))[:,:,::-1],im).mean()
            print('difference',k,round(delta,3))
            assert delta<4,(k,delta)
if __name__=='__main__':
 check()
 for alpha in [1,0]:
    for i in range(2):encode(i,alpha)
