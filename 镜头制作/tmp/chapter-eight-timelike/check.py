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
    times=np.arange(N-switch)/60
    sol=solve_ivp(ode,(0,times[-1]),[*last['eye'][:2],0,0,S0,0,0],method='DOP853',t_eval=times,rtol=2e-13,atol=1e-14)
    q=np.array([p['eye'] for p in frames])
    B=np.array([p['basis'] for p in frames]).reshape(-1,3,3)
    p=np.array([p['p'] for p in frames])
    g=np.sqrt(1+(p*p).sum(1))
    beta=np.linalg.norm(p,axis=1)/g
    sc=np.array([p['scale'] for p in frames])
    clock=np.array([p['time'] for p in frames])
    obs=np.column_stack([q[:,:2],p[:,:2],sc,np.arctan2(-B[:,0,0],B[:,0,1])])
    err=np.abs(sol.y[:6].T-obs[switch:]).max(0)
    print('integration max abs errors x y px py S yaw',err,'beta',beta[-1])
    assert err.max()<1e-8 and np.max(abs(clock[switch:]-(time0+sol.y[-1]/c)))<1.e-12
    assert np.max(np.abs(B@B.transpose(0,2,1)-np.eye(3)))<1e-12
    assert np.max(np.abs(sc/S0-g))<1e-10 and np.all(np.diff(beta[switch:])>0)
    assert all(np.allclose(p['eye'],last['eye']) and np.allclose(p['basis'],last['basis']) and not any(p['p']) for p in frames[:switch+1])
    assert np.allclose(clock[:switch+1]-last['time'],np.arange(1,switch+2)*S0/60)
    assert all(p['chair']==last['chair'] and p['c']==299792458 and p['hfov']==119 and not p['spacelike'] and p['shift'] and p['clockShift'] and p['restTime']==-1 for p in frames)
    d=here.parent/'chapter-eight-chair-flow'
    chair=frames[0]['chair']
    v=.34*np.array(json.loads((d/'geometry.json').read_text())['vertices'])@np.array(chair['axes']).reshape(3,3).T+chair['pos']
    h=ConvexHull(v)
    sep=(q@h.equations[:,:3].T+h.equations[:,3]).max(1)
    assert sep.min()>1 and np.max(np.linalg.norm(q[:,:2],axis=1))<9 and np.min(np.linalg.norm(q[:,:2],axis=1))>1
    print('chair clearance lower bound',sep.min(),'captions',captions(project)[469:472])

def remux():
    sp.run([ff,'-v','error','-n','-i','review-range.mp4','-c','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart','review709.mp4'],check=True)

def placed():
    backup=here/'before-live.prproj'
    old=contents(backup);new=contents(project)
    from follow import jobs, row
    def key(j,a,b,path):
        return ('传送门','VideoClipTrack',j,'ClipItems',a*4233600000,b*4233600000,path.name)
    assert old-new==Counter(key(j,a,b,src) for a,b,j,src,dst in jobs() if a!=start)
    assert new-old==Counter(key(j,a,b,dst) for a,b,j,src,dst in jobs())
    caps=captions(project)
    assert len(caps)==599 and caps==captions(backup)
    assert [(a,b) for a,b,t in caps[469:471]]==[(start,132824),(132824,end)]
    print('4 replaced V2, 2 new items, captions',len(caps))
    files=sorted(here.glob('final-*.png'))
    assert len(files)==46,len(files)
    for k in [start-1,end]:
        assert np.array_equal(cv.imread(f'before-{k}.png'),cv.imread(f'final-{k}.png'))
    montage(files,str(here/'pr.jpg'),372,5)
    delta=[]
    for path in files:
        k=int(path.stem.split('-')[-1])-start
        if k<0 or k>=N:continue
        actual=cv.imread(str(path))
        diff=cv.absdiff(actual,frame(k))
        delta.append(diff[115:948,336:].mean())
        spot=actual[:112,1550:]
        raw=frame(k)[:112,1550:]
        amount=np.count_nonzero(np.all(spot>215,axis=2) & np.any(raw<172,axis=2))
        assert (amount>1300 if k>=switch else amount<100),(k,amount)
        if k==592:
            target=actual[418:426,730:1150]
            assert ((target[:,:,2]>215)&(target[:,:,1]>170)&(target[:,:,0]<100)).sum()>300
    for file in files[:-1]:
        f=int(file.stem[-6:])
        if f<129620 or 130630<=f<131578:continue
        y=panel_y(f-start) if f>=start else row(f)
        im=cv.imread(str(file))
        stripe=im[y:y+32,13:250]
        assert np.count_nonzero(np.min(stripe,axis=2)>195)>340,(f,y)
    print('PR max RGB mean error excluding captions/side panel',max(delta))
    assert max(delta)<4.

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
    for file in sorted(here.glob('final-*.png'))[-28:-1]:
        i=int(file.stem.split('-')[-1])-start+lead
        ref=cv.resize(cv.imread(str(file)),(480,270),interpolation=cv.INTER_AREA)
        diff=cv.absdiff(thumbs[i],ref)
        results.append([diff.mean(),diff[245:260].mean(),diff[40:219,:70].mean()])
    print('peak review vs PR on full image, captions, parameters',np.max(results,axis=0))
    assert (np.max(results,axis=0)<[4.,6.,7.]).all()
    if path!=preview:
        assert not preview.exists()
        path.rename(preview)
def sequence():
    target=root/'视频输出'/'第八节_柱坐标度规至类时测地线_侧标联动_PR预览.mp4'
    path=here/'sequence709.mp4'
    if not path.exists() and not target.exists():
        sp.run([ff,'-v','error','-n','-i','sequence.mp4','-c','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',path],check=True)
    if not path.exists():path=target
    verify(path,3652)
    refs={int(f.stem[-6:]):f for f in here.glob('final-*.png')}
    diffs=[]
    with sp.Popen([ff,'-v','error','-xerror','-i',path,'-vf','scale=480:270:in_color_matrix=bt709:out_range=pc:flags=area,format=bgr24','-f','rawvideo','-'],stdout=sp.PIPE) as proc:
        for k in range(129515,133167):
            im=np.frombuffer(proc.stdout.read(480*270*3),np.uint8).reshape(270,480,3)
            assert im.mean()>30,k
            if k in refs:
                ref=cv.resize(cv.imread(str(refs[k])),(480,270),interpolation=cv.INTER_AREA)
                diff=cv.absdiff(im,ref)
                diffs.append([diff.mean(),diff[40:220,:70].mean(),diff[244:260].mean()])
        assert not proc.stdout.read() and proc.wait()==0
    print('full sequence vs PR',len(diffs),np.max(diffs,axis=0))
    assert len(diffs)==45 and (np.max(diffs,axis=0)<[4,7,6]).all()
    if path!=target:path.rename(target)

if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()

