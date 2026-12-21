from eight import *
from PIL import Image,ImageFilter
import cv2 as cv,math
from functools import lru_cache
from types import SimpleNamespace
cv.setNumThreads(3)
def encode(j,func,kind='rgb24',crf=11):
 if done(j):return
 space()
 print("ASSEMBLE",j,time.ctime(),flush=True)
 with sp.Popen(encoder(stage/f'{j}.part.mp4',kind,crf),stdin=sp.PIPE) as p:
    for k in range(size(j)):
        v=func(k)
        if isinstance(v,Path):v=v.read_bytes()
        if isinstance(v,np.ndarray):
            assert v.shape==(1080,1920,3) and v.dtype==np.uint8
            v=memoryview(np.ascontiguousarray(v))
        p.stdin.write(v)
    p.stdin.close()
    assert p.wait()==0
 finish(j)
def shot(n,k,s='take'):return work/n/s/('%04d.png'%k)
def readjson(n,f):return json.loads((dr(n)/(f+'.json')).read_text('utf8'))
def code(n,f,a,b):
 u=(dr(n)/(f+'.py')).read_text('utf8')
 return u[u.index(a):u.index(b,u.index(a)+len(a))]
def first():
 if done(323) and done(324):return
 d=dr('soft-turn');p=work/'soft-turn';p.mkdir(exist_ok=True)
 beyond=p/'beyond';room=p/'room'
 data=readjson('soft-turn','external')
 sp.run(['node','view.cjs',str(beyond),'95:'+str(len(data['views'])),'1920','2'],cwd=d,check=True,timeout=800)
 sp.run(['node','render.cjs',str(room),'95:106','1920','2',str(beyond)],cwd=d,check=True,timeout=500)
 idx=readjson('soft-turn','resolve')
 @lru_cache(2)
 def src(k):
    if k==0:return cv.imread(str(dr('weyl-flat')/'full/394.png'))
    if k<106:
        a=dr('inward')/'room' if k<91 else d/'room' if k<95 else room
        return cv.imread(str(a/f'{k:03d}.png'))
    ims=[cv.imread(str(beyond/f'{j:03d}.png'))for j in idx[str(k)]]
    if len(ims)==1:return ims[0]
    return cv.convertScaleAbs(np.sum(ims,axis=0,dtype=np.uint16),alpha=1/len(ims))
 if shot('clock-edges',0).exists():
    print('seam to clock',cv.absdiff(src(120),cv.imread(str(shot('clock-edges',0)))).mean(),flush=True)
 encode(323,lambda k:src(min(k,120)),'bgr24')
 encode(324,lambda k:src(120),'bgr24')
def smooth(k,a,b):
 x=min(1.,max(0.,(k-a)/(b-a)))
 return x**3*(10+x*(-15+6*x))
def holds():
 for n,k,clips in [('future',1408,range(337,341)),('zero-pair',64,[347])]:
    if all(done(j) for j in clips):continue
    if not shot(n,k).exists():continue
    master=Image.open(shot(n,k)).convert('RGB')
    @lru_cache(2)
    def blurred(a):
        if a==0:return np.asarray(master)
        return np.array(Image.blend(master.filter(ImageFilter.GaussianBlur(a*20)),Image.new('RGB',master.size),.27*a))
    i=0
    for j in clips:
        def frame(k):
            f=k+i
            a=smooth(min(f,479-f),0,35) if n=='zero-pair' else smooth(f,0,42)*(1-smooth(f,961,1006))
            return blurred(a)
        encode(j,frame);i+=size(j)
def waves():
 n='wave-follow'
 if all(done(j) for j in range(350,357)):return
 data=readjson(n,'master')
 raw=lambda k:shot('sync-pass',k+769)
 env=dict(globals(),p=work/n,raw=raw,framepath=lambda k:raw(k) if k<=-643 else shot(n,k,'master'),frame=lambda k:data[str(k)])
 u=code(n,'deliver','def plate(k):','def lines():').replace("t=cam['coordinateTime']/C","").replace("np.array(tower(t))","np.array(o['rows'])")
 exec(u,env)
 i=-769
 for j in range(350,357):
    if not shot(n,i+size(j)-1,'master').exists():break
    encode(j,lambda k:env['plate'](k+i),'png');i+=size(j)
def chain():
 n='ray-chain'
 def prev(i):
    if i<=0:return shot('zero-pair',502)
    f=i-1
    if f<=126:return shot('sync-pass',f)
    if f<252:return shot('wave-follow',f-769,'recut')
    return shot('wave-follow',f-769,'master')
 env=dict(globals(),p=work/n,previous_path=prev,pic=lambda _,k:shot(n,k,'final'))
 exec(code(n,'camera','def ramp(','def mix(')+code(n,'camera','def rewind(','def pose(')+code(n,'deliver','def plate(k):','def lines():'),env)
 for j in (357,358):
    i=0 if j==357 else 278
    encode(j,lambda k:env['plate'](k+i),'png')
args=[ff,'-v','error','-xerror','-nostdin']
exec(code('bound-ray','compose','def read_frame','@lru_cache'))
def recall():
 n='weyl-recall'
 env=dict(globals(),p=work/n,folder=media,old=readjson('ray-chain','plan')[-1],new324=output(324))
 u=code(n,'deliver','def ease(','def output(').replace("folder/'第八节_时空构造结论_双门停留.mp4'","new324").replace("p/'frames'/'background'","p/'background'")
 exec(u,env)
 encode(359,lambda k:env['opening'](k)[0],crf=10)
 encode(360,lambda k:env['pane'](1)[0],crf=10)
def shrink():
 n='shrinking-gate'
 last=read_frame(output(360),368)
 env=dict(globals(),m=SimpleNamespace(path=lambda name,k:shot(n,k,name)),prior_layers=lambda:(last,),ease=smooth)
 u=code(n,'deliver','def rgb(','@lru_cache')+code(n,'deliver','def source(k):','@lru_cache(None)\ndef question()')
 exec(u,env)
 @lru_cache(1)
 def frame(k):return env['pixelate'](k,env['source'](k))
 encode(361,frame,crf=10)
 encode(362,lambda k:frame(316),crf=10)
def desk():
 n='curved-cloth'
 sys.path.insert(0,str(dr(n)));sys.path.insert(0,str(root/'剪辑/场景模板/分屏'))
 from grid_paper import page,ease
 from 分割线 import draw_divider
 old=readjson('shrinking-gate','plan')[-1]
 old[2]=str(output(362))
 env=dict(globals(),old=old,page=page,ease=ease,draw_divider=draw_divider)
 exec(code(n,'deliver','@lru_cache(1)\ndef prior','def encode('),env)
 encode(363,env['output'],crf=10)
if __name__=='__main__':
 for name in sys.argv[1:]:
    try:globals()[name]()
    except Exception:traceback.print_exc();sys.exit(1)
