from camera import *
import os,subprocess as sp,cv2 as cv
from functools import lru_cache
paper=p.parent/'chapter-eight-bound-ray'
sys.path.insert(0,str(paper))
from compose import ff,probe,args,read_frame,h264,details
sys.path.insert(0,str(p.parent/'film-parameter-overlay'))
from make import line_image,orange
from PIL import ImageDraw,ImageFont,ImageFilter,ImageChops
prev=json.loads((prior/'plan.json').read_text('utf8'))
old=json.loads((p.parent/'chapter-eight-zero-pair/plan.json').read_text('utf8'))[-1]
folder=root/'剪辑/视频'
names=['交会对时自穿_等大波先行像','口袋空间_等大波先行像','束缚光路循环展开_等大波先行像','零级门恢复等大','等大没有同时发生','等大波逐级传播','时间缩放与等大波']
local=[-769,-517,-265]+cuts
plan=[[first+a,first+b,(folder/('第八节_'+name+'.mp4')).as_posix(),prev[i][3] if i<3 else (folder/'逐帧无损'/('第八节_'+name+'_场景参数.mov')).as_posix()] for i,(a,b,name) in enumerate(zip(local,local[1:],names))]
out=p/'out';out.mkdir(exist_ok=True)
sample=root/'视频输出/第八节_自穿至等大波_连续预览.mp4'
movie=p/'preview.mp4'; lead=42
def staged(i,j):return Path(plan[i][2+j]) if j and i<3 else out/Path(plan[i][2+j]).name
def raw(k):return prior/'frames/master'/('%04d.png'%(k+769))
def framepath(k):return raw(k) if k<=-643 else pic('master',k)
def plate(k):
 path=framepath(k)
 if not (-642<=k<-517):return path
 # The first crossing still has intersecting flat chart slabs. Keep the
 # exact cylindrical development on rays outside the changed level bounds.
 dest=p/'recut'/path.name
 if dest.exists():return dest
 dest.parent.mkdir(exist_ok=True)
 oldimg=cv.imread(str(raw(k)));img=cv.imread(str(path))
 o=frame(k);cam=o['camera'];q=np.array(cam['state']['q']);E=np.array(cam['E'])[:,1:]
 t=cam['coordinateTime']/C
 coeff=960/math.tan(math.radians(o['fov']/2))
 for x,R,_,u in np.array(tower(t)).reshape(-1,4):
  if R<=u:continue
  a,b,c=E@(np.array([x,0.,.2])-q)
  # Sphere enclosing the aperture, both caps, and the entire sign.
  h=1.69*R
  if c<=h:continue
  def bound(a):
   s=h*math.sqrt(c*c+a*a-h*h)
   return (coeff*(a*c-s)/(c*c-h*h),coeff*(a*c+s)/(c*c-h*h))
  l,r=bound(a);w,z=bound(-b)
  x0=max(0,math.floor(960+l)-2);x1=min(1920,math.ceil(960+r)+2)
  y0=max(0,math.floor(540+w)-2);y1=min(1080,math.ceil(540+z)+2)
  if x0<x1 and y0<y1:oldimg[y0:y1,x0:x1]=img[y0:y1,x0:x1]
 assert cv.imwrite(str(dest),oldimg,[cv.IMWRITE_PNG_COMPRESSION,2])
 return dest
def lines():
    cwd=Path.cwd()
    os.chdir(root)
    try:
        sys.path.insert(0,str(p.parent/'chapter-six-intuition'))
        from captions import captions
        data=captions(root/'剪辑/传送门.prproj')
    finally:os.chdir(cwd)
    sub=[r for r in data if first-769-lead<r[1] and r[0]<end]
    assert [list(r[:2]) for r in sub]==[r[:2] for r in [old]+plan],sub
    assert sub[-1][2]=='这是刚才时间一同发生尺度缩放产生的时差的效应。'
    return sub
def check():
 print(lines())
 master=json.loads((p/'master.json').read_text('utf8'))
 assert all(master[str(k)]=={**frame(k),'rows':tower(frame(k)['camera']['coordinateTime']/C)} for k in range(-642,N))
 assert np.allclose(frame(0)['camera']['state']['q'],cam['state']['q'])
 assert np.allclose(frame(0)['camera']['E'],cam['E']) and abs(frame(0)['fov']-58)<1e-7
 assert np.all(np.diff([rulerAt(k) for k in range(N)])>=0) and abs(rulerAt(N-1)-16)<1e-12
 assert np.allclose([size(timing(k)[0]) for k in (0,212,N-1)],[1,2,2])
 times=[timing(k)[0]for k in range(N)]
 print('start, final',t0,times[-1],'peak',max(timing(k)[1] for k in range(N)))
 for n in range(5):
  a,b=np.searchsorted(times,np.array([growth,growth+duration])*2**n)
  print(n,'start/end',a,b,'radius',size(times[b]/2**n)*2**n)
  assert size(times[b]/2**n)*2**n==size(times[b]/2**(n+1))*2**(n+1)
 last=frame(N-1)
 (p/'next.json').write_text(json.dumps({**scene,'camera':last['camera'],'settings':{**scene['settings'],'fov':last['fov']}},ensure_ascii=False),'utf8')
 (p/'timing.json').write_text(json.dumps(dict(start=growth,duration=duration,frame=end,tNext=timing(N)[0],maxRate=max(timing(k)[1] for k in range(N)),finalRuler=rulerAt(N-1)),indent=1),'utf8')
@lru_cache(None)
def base():
 f=read_frame(prev[-1][3],264,False)
 assert not (f[444:,:,3].any() or f[:,384:,3].any())
 return Image.fromarray(f[:450,:384].copy())
def colour(w):return tuple(round(255+(c-255)*w) for c in orange)
@lru_cache(150)
def fasticon(value):
 S=4
 mask=Image.new('L',(260*S,86*S));draw=ImageDraw.Draw(mask)
 for x in (11,46):draw.polygon([(x*S,23*S),((x+35)*S,43*S),(x*S,63*S)],fill=255)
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
def panel(k):
 im=base().copy()
 t,rate=timing(k)
 if k>=74:
  im.paste((0,0,0,0),(0,364,384,401))
  R=size(t)
  s='B 门尺度：×%.3f（R=%.3f m）'%(R/2,R) if k<212 else 'B 门尺度：×1（R=2 m）'
  im.alpha_composite(line_image(s,colour(1-smooth(k,212,242))),(13,365))
 if k>=296:
  im.paste((0,0,0,0),(0,402,384,450))
  im.alpha_composite(line_image('随身尺度：×%.3f'%rulerAt(k),colour(1-smooth(k,1084,1114))),(13,405))
 return im
def fg(k):
 im=Image.new('RGBA',(1920,450));im.paste(panel(k),(0,0))
 op=smooth(k,216,234)*(1-smooth(k,1057,1075))
 if op>0:
  rate=timing(k)[1]
  icon=fasticon('%.2f'%rate).copy()
  icon.putalpha(icon.getchannel('A').point(lambda a:round(a*op)))
  im.paste(icon,(1680,9))
 return im.tobytes()
def encode(i,alpha):
    a,b=local[i:i+2]
    dest=staged(i,alpha)
    if not dest.exists():
        tmp=dest.with_suffix('.working'+dest.suffix)
        cmd=args+['-y']
        if alpha:
            cmd+=['-f','rawvideo','-pix_fmt','rgba','-s','1920x450','-framerate','60','-i','pipe:0','-vf','format=argb,pad=1920:1080:0:0:color=black@0,setsar=1','-an','-frames:v',str(b-a),'-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000','-movflags','+faststart']
        else:cmd+=['-f','image2pipe','-framerate','60','-vcodec','png','-threads','4','-i','pipe:0']+h264(b-a,'fast',10)
        with sp.Popen(cmd+[tmp],stdin=sp.PIPE) as enc:
            for k in range(a,b):
                if alpha:enc.stdin.write(fg(k))
                else:
                    t=time.monotonic()
                    while not framepath(k).exists():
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
            assert im[:450].tobytes()==fg(k) and not im[450:,:,3].any(),k
        else:
            delta=cv.absdiff(cv.imread(str(plate(k)))[:,:,::-1],im).mean()
            print('difference',k,round(delta,3))
            assert delta<4,(k,delta)
if __name__=='__main__':
 check()
 for i in range(3):encode(i,0)
 for i in range(3,len(plan)):encode(i,1)
 for i in range(3,len(plan)):encode(i,0)
