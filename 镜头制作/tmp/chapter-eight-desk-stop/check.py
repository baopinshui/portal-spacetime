"""Validate the exposure, clocks, Premiere timeline and final 60 fps review."""
from finish import *
from scene import last
from montage import montage
import numpy as np, cv2 as cv
from scipy.integrate import simpson
from collections import Counter
import gzip,xml.etree.ElementTree as ET
from math import sin,cos,pi,tan,hypot,atan2
os.chdir(root)
sys.path.insert(0,str(here.parent/'chapter-six-intuition'))
from captions import captions
os.chdir(here)

def contents(path):
    tree=ET.fromstring(gzip.decompress(path.read_bytes()))
    ids={x.get('ObjectID'):x for x in tree}
    unique={x.get('ObjectUID'):x for x in tree}
    out=Counter()
    for s in tree.findall('Sequence'):
        for group in s.findall('TrackGroups/TrackGroup/Second'):
            for ref in ids[group.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                tr=unique[ref.get('ObjectURef')]
                for kind in ['ClipItems','TransitionItems']:
                    for entry in tr.findall('.//'+kind+'/TrackItems/TrackItem'):
                        obj=ids[entry.get('ObjectRef')]
                        item=obj.find('.//TrackItem')
                        label=obj.find('.//SubClip')
                        name=ids[label.get('ObjectRef')].findtext('Name') if label is not None and label.get('ObjectRef') else ''
                        out[(s.findtext('Name'),tr.tag,int(ref.get('Index')),kind,int(item.findtext('Start') or 0),int(item.findtext('End')),name)]+=1
    return out

def samples():
    # Independent check against the original, unreduced first-order camera ODE.
    from scipy.integrate import solve_ivp
    from scipy.spatial import ConvexHull
    from scene import slow,c,S0,K,time0
    def ode(t,state):
        x,y,px,py,scale,a,L=state
        ax,ay=np.array([y,-x])*K/(x*x+y*y)
        g=hypot(1,px,py)
        z=px*ax+py*ay
        scale_factor=c*scale/slow
        return scale_factor*np.array([px,py,ax+px*z,ay+py*z,z*scale,(py*ax-px*ay)/(1+g),g])
    times=np.arange(cut-switch)/60
    sol=solve_ivp(ode,(0,times[-1]),[*last['eye'][:2],0,0,S0,0,0],method='DOP853',t_eval=times,rtol=2e-13,atol=1e-14)
    q=np.array([p['eye'] for p in frames])
    B=np.array([p['basis'] for p in frames]).reshape(-1,3,3)
    p=np.array([p['p'] for p in frames])
    g=np.sqrt(1+(p*p).sum(1))
    beta=np.linalg.norm(p,axis=1)/g
    sc=np.array([p['scale'] for p in frames])
    clock=np.array([p['time'] for p in frames])
    obs=np.column_stack([q[:,:2],p[:,:2],sc,np.arctan2(-B[:,0,0],B[:,0,1])])
    err=np.abs(sol.y[:5].T-obs[switch:cut,:5]).max(0)
    print('integration max abs errors x y px py S',err,'beta',beta[cut-1])
    assert err.max()<1e-8 and np.max(abs(clock[switch:cut]-(time0+sol.y[-1]/c)))<1.e-12
    assert np.max(np.abs(B@B.transpose(0,2,1)-np.eye(3)))<1e-12
    assert np.max(np.abs(sc[:cut]/S0-g[:cut]))<1e-10 and np.all(np.diff(beta[switch:cut])>0)
    assert all(np.allclose(p['eye'],last['eye']) and np.allclose(p['basis'],last['basis']) and not any(p['p']) for p in frames[:switch+1])
    assert np.allclose(clock[:switch+1]-last['time'],np.arange(1,switch+2)*S0/60)
    assert all(p['chair']==last['chair'] and p['c']==299792458 and 65<=p['hfov']<=119 and not p['spacelike'] and p['shift'] and p['clockShift'] and p['restTime']==-1 for p in frames)
    d=here.parent/'chapter-eight-chair-flow'
    chair=frames[0]['chair']
    v=.34*np.array(json.loads((d/'geometry.json').read_text())['vertices'])@np.array(chair['axes']).reshape(3,3).T+chair['pos']
    h=ConvexHull(v)
    sep=(q@h.equations[:,:3].T+h.equations[:,3]).max(1)
    assert sep.min()>1 and np.max(np.linalg.norm(q[:,:2],axis=1))<9 and np.min(np.linalg.norm(q[:,:2],axis=1))>1
    print('chair clearance lower bound',sep.min(),'captions',captions(project)[469:472])

    from layout import local
    print('desk local',local(q[cut-1]),local(q[stop]),'stop speed/rate',beta[stop],sc[stop])
    assert np.all(q[stop:]==q[stop]) and np.all(B[stop:]==B[stop]) and np.all(sc[stop:]==1) and np.all(beta[stop:]==0)
    assert np.max(np.abs(np.diff(clock[stop:])-1/60))<1e-12
    assert np.diff(beta[cut+5:stop+1]).max()<=0 and np.diff(sc[cut+3:stop+1]).max()<=0
    # Compare displacement and coordinate time against the original camera law throughout braking.
    from scene import c,slow,momentum,scale,base
    def braking(t,q):
        v=momentum(t)
        return np.r_[v,hypot(1,*v)]*(c/(slow*60))*scale(t,q)
    i=cut-1
    test=solve_ivp(braking,(0,stop-i),[*q[i],0.],method='DOP853',t_eval=np.arange(stop-i+1),rtol=1e-13,atol=1e-14)
    print('brake position max',abs(test.y[:3].T-q[i:stop+1]).max())
    assert abs(test.y[:3].T-q[i:stop+1]).max()<1e-7
    assert abs(clock[i:stop+1]-(clock[i]+test.y[3]/c)).max()<1e-12
    print('cut, stop timestamps',start+cut,start+stop)

def remux():
    sp.run([ff,'-v','error','-n','-i','review-range.mp4','-c','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart','review709.mp4'],check=True)

def placed():
    backup=here/'before-live.prproj'
    old=contents(backup);new=contents(project)
    def key(j,a,b,path):
        return ('传送门','VideoClipTrack',j,'ClipItems',a*4233600000,b*4233600000,path.name)
    previous=[Path('第八节_自由释放与类时测地线_解析式.mp4'),Path('第八节_自由释放与类时测地线_解析式_双左三角_场景参数.mov')]
    assert old-new==Counter(key(j,start,start+cut,path) for j,path in enumerate(previous)),old-new
    assert new-old==Counter(key(j,start+a,start+b,paths[i]) for j,paths in enumerate([pictures,panelfiles]) for i,(a,b) in enumerate(segments)),new-old
    assert captions(backup)==captions(project) and len(captions(project))==599
    print('clip ranges ok',len(captions(project)),captions(project)[469:473])
    qa=sorted(here.glob('final-*.png'))
    assert len(qa)==27
    montage(qa,'pr.jpg',372,4)
    assert np.array_equal(cv.imread('before-133353.png'),cv.imread('final-133353.png'))
    diff=[]
    for path in qa:
        k=int(path.stem[-6:])-start
        if not 0<=k<N: continue
        img=cv.imread(str(path))
        raw=frame(k)
        delta=cv.absdiff(img,raw)
        diff.append(delta[115:933,325:].mean())
        mask=np.count_nonzero(np.all(img[:110,1550:]>215,axis=2) & np.any(raw[:110,1550:]<172,axis=2))
        assert (mask>1250 if switch<=k<stop else mask<130),(k,mask)
    print('max abs mean error PR vs sources',max(diff))
    assert max(diff)<4

def check_video():
    path=here/'review709.mp4'
    if not path.exists():path=preview
    verify(path,lead+N)
    info=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_entries','frame=best_effort_timestamp_time',path]))
    t=np.array([float(f['best_effort_timestamp_time']) for f in info['frames']])
    assert len(t)==lead+N and np.max(abs(t-np.arange(lead+N)/60))<1e-5
    proc=sp.Popen([ff,'-v','error','-xerror','-i',path,'-vf','scale=480:270:in_color_matrix=bt709:out_range=pc:flags=area,format=bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
    thumbs=np.frombuffer(proc.stdout.read(),np.uint8).reshape(-1,270,480,3)
    assert proc.wait()==0 and len(thumbs)==lead+N
    diff=np.array([cv.absdiff(a,b).mean() for a,b in zip(thumbs,thumbs[1:])])
    print('review brightness',thumbs.mean((1,2,3)).min(),'cut',diff[lead-1],'peak change',diff.max(),np.argmax(diff)-lead+1)
    assert cv.absdiff(thumbs[lead-1,:233],thumbs[lead,:233]).mean()<3 and diff.max()<17 and thumbs.mean((1,2,3)).min()>35
    results=[]
    for file in sorted(here.glob('final-*.png'))[:-1]:
        i=int(file.stem.split('-')[-1])-start+lead
        ref=cv.resize(cv.imread(str(file)),(480,270),interpolation=cv.INTER_AREA)
        diff=cv.absdiff(thumbs[i],ref)
        results.append([diff.mean(),diff[245:260].mean(),diff[40:219,:70].mean()])
    print('peak review vs PR on full image, captions, parameters',np.max(results,axis=0))
    assert (np.max(results,axis=0)<[4.,6.,7.]).all()
    print('desk max frame delta',diff.mean(), 'end ref',thumbs[-1].mean())
    if path!=preview:
        assert not preview.exists()
        path.rename(preview)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()

