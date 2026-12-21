"""Validate the exposure, clocks, Premiere timeline and final 60 fps review."""
from finish import *
from scene import last, previous, a0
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
    q=np.array([p['eye'] for p in frames])
    phi=np.unwrap(np.arctan2(q[:,1],q[:,0]))
    sc=np.array([p['scale'] for p in frames])
    times=np.array([p['time'] for p in frames])
    B=np.array([p['basis'] for p in frames]).reshape(-1,3,3)
    assert np.allclose(q[0],last['eye']) and np.allclose(B[0].ravel(),last['basis'])
    assert np.max(np.abs(B@B.transpose(0,2,1)-np.eye(3)))<1e-12
    assert (np.diff(phi)<0).all() and np.max(np.abs(2**(1-(phi-a0)/(2*pi))-sc))<1.e-12
    assert all(p['chair']==last['chair'] and p['c']==299792458 and p['hfov']==119 for p in frames)
    assert all((not p['spacelike'] and p['shift'] and p['clockShift'] and p['restTime']==-1) for p in frames[switch:])
    assert abs((times[0]-last['time'])*60-2)<1.e-11
    error=simpson(sc,dx=1/60)-(times[-1]-times[0])
    from scene import scale
    mid=np.array([scale(i+.5) for i in range(N-1)])
    rateerr=np.max(np.abs(60*np.diff(times)-(sc[1:]+4*mid+sc[:-1])/6))
    print('max frame mean rate error / Simpson',rateerr)
    assert abs(error)<1.e-8 and rateerr<1e-8
    older=json.loads((here.parent/'chapter-eight-fourvector/poses.json').read_text())
    assert abs(4*older[-1]['scale']-sc[-1])<1e-10
    assert np.allclose(q[-1],older[-1]['eye']) and np.allclose(B[-1].ravel(),older[-1]['basis'])
    print('last caption, turns of long hand',(times[-1]-times[729])/10)
    cut=cv.absdiff(cv.imread(str(previous/'corrected/581.png')),frame(0)).mean()
    # WebGL blit uses different rounding from the former browser 2D resolve.
    reference=cv.imread(str(here.parent/'chapter-eight-fourvector/full/000.png'))
    assert cv.absdiff(reference,frame(0)).max()<=1 and cv.absdiff(reference,cv.imread(str(previous/'corrected/581.png'))).mean()<.1
    print('sweep, scale, time, integrated error, mean cut delta',np.rad2deg(phi[0]-phi[-1]),sc[-1],times[-1],error,cut)
    print('caps',captions(project)[465:469])

def hand_error(im,k,period):
    # Project points on the actual cylindrical clock at azimuth zero. The long hand
    # is isolated outside the short hand, the latter in the inner annulus.
    p=frames[k]
    x,y,z=p['eye']
    a=atan2(y,x); r=hypot(x,y)
    f=960/tan(p['hfov']*pi/360)
    d=np.arange(-9,9.01,.05)
    turn=2*pi*(p['time']/period+d[:,None]/360)
    h=.52*(np.linspace(.59,.71,14) if period==10 else np.linspace(.25,.50,25))
    b=h*np.sin(turn)-a
    u=959.5+f*np.sin(b)/(r-np.cos(b))
    v=539.5-f*(3.25+h*np.cos(turn)-z)/(r-np.cos(b))
    patch=cv.remap(im,u.astype('f'),v.astype('f'),cv.INTER_LINEAR)
    signal=np.maximum(0.,patch[:,:,1].mean(1)-50)
    assert signal.max()>80,(k,period,signal.max())
    return float(d@signal/signal.sum())

def clock():
    for k in [729,772,816,850,898,915]:
        im=cv.imread(str(here/'full'/f'{k:03d}.png'))
        err=[hand_error(im,k,j) for j in [10,60]]
        print('clock hand, degrees',k,err)
        assert max(abs(x) for x in err)<.5

def placed():
    backup=here/'before-live.prproj'
    old=contents(backup);new=contents(project)
    wanted=Counter([('传送门','VideoClipTrack',j,'ClipItems',start*4233600000,end*4233600000,p.name.replace('_黄字加绕两圈',''))for j,p in enumerate([v1,v2])])
    assert old-new==wanted,old-new
    delta=Counter([('传送门','VideoClipTrack',j,'ClipItems',start*4233600000,end*4233600000,p.name)for j,p in enumerate([v1,v2])])
    assert new-old==delta,new-old
    caps=captions(project)
    assert len(caps)==599 and caps==captions(backup)
    assert [(a,b) for a,b,t in caps[465:469]]==[(start,131856),(131856,132042),(132042,132307),(132307,end)]
    print('only new V1+V2',new-old,'unchanged',sum(old.values()),'captions',len(caps))
    files=sorted(here.glob('qa-*.png'))
    assert len(files)==35,len(files)
    for k in [start-1,end]:
        assert np.array_equal(cv.imread(f'before-{k}.png'),cv.imread(f'qa-{k}.png'))
    tile=cv.imread('qa-131949.png')[25:345,460:1460]
    cv.imwrite('PR亮黄高亮.png',tile)
    b,g,r=cv.split(tile)
    # Check each yellow object against its original artwork. 4:2:0 blends
    # chroma at the outline, so only use the solid interiors as colour references.
    source=frame(371)[25:345,460:1460]
    b0,g0,r0=cv.split(source)
    assert not ((r<150)&(g>190)&(b>195)).any()
    ref=((r0>210)&(g0>180)&(b0<100)).astype('uint8')
    interior=cv.erode(ref,np.ones((3,3),np.uint8))>0
    for a,z,l,h in [(170,295,78,186),(170,295,522,711),(296,315,78,186),(296,315,522,711)]:
        pixels=tile[a:z,l:h][interior[a:z,l:h]]
        mean=np.median(pixels,axis=0)[::-1]
        print('PR yellow, median RGB',mean)
        assert len(pixels)>30 and mean[0]>225 and mean[1]>200 and mean[2]<90
    montage(files,str(here/'pr.jpg'),372,5)
    delta=[]
    for path in files:
        k=int(path.stem.split('-')[-1])-start
        if k<0 or k>=N:continue
        actual=cv.imread(str(path))
        diff=cv.absdiff(actual,frame(k))
        delta.append(diff[:948,336:].mean())
        if k>=729:
            err=[hand_error(actual,k,j) for j in [10,60]]
            print('Premiere hand, degrees',k,err)
            assert max(abs(x) for x in err)<.6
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
    assert diff[lead-1]<3 and diff.max()<17 and thumbs.mean((1,2,3)).min()>35
    results=[]
    for file in sorted(here.glob('qa-*.png'))[:-1]:
        i=int(file.stem.split('-')[-1])-start+lead
        ref=cv.resize(cv.imread(str(file)),(480,270),interpolation=cv.INTER_AREA)
        diff=cv.absdiff(thumbs[i],ref)
        results.append([diff.mean(),diff[245:260].mean(),diff[40:118,:70].mean()])
    print('peak review vs PR on full image, captions, parameters',np.max(results,axis=0))
    assert (np.max(results,axis=0)<[4.,6.,7.]).all()
    if path!=preview:
        assert not preview.exists()
        path.rename(preview)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()

