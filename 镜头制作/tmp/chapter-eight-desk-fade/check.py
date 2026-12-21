"""Validate the exposure, clocks, Premiere timeline and final 60 fps review."""
from finish import *
from scene import last
sys.path.insert(0,str(here.parent/'chapter-eight-vortex'))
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
    from scene import center,source,omega,fadeout
    prior=json.loads((source/'poses.json').read_text('utf8'))
    assert frames[:cut]==prior[:cut]
    q=np.array([m['eye'] for m in frames])
    B=np.array([m['basis'] for m in frames]).reshape(-1,3,3)
    assert np.max(np.abs(B@B.transpose(0,2,1)-np.eye(3)))<1e-12
    arc=q[stop-28:]-center
    ang=np.unwrap(np.arctan2(arc[:,1],arc[:,0]))
    rates=np.degrees(np.diff(ang))*60
    speed=np.linalg.norm(np.diff(arc,axis=0),axis=1)*60
    print('angular velocity across handoff (degrees/s)',rates[22:35], 'min speed',speed.min())
    assert np.all(rates>3) and np.allclose(rates[26:],6,atol=.004)
    assert all(m['chair'] is False for m in frames[cut:])
    assert all(m['scale']==1 and not any(m['p']) and m['hfov']==66 for m in frames[stop:])
    assert np.max(abs(np.diff([m['time'] for m in frames[stop:]])-1/60))<1e-11
    assert np.allclose([m['eye'] for m in frames[cut:cut+fadeout]],[m['eye'] for m in prior[cut:cut+fadeout]],atol=1e-7)
    for i in [cut,cut+16,cut+32,stop,N-1]:
        blank=cv.imread(str(here/'full'/f'{i:03d}.png'))
        assert np.array_equal(frame(i),blank) if i>=cut+fadeout else np.array_equal(frame(i),cv.addWeighted(cv.imread(str(source/'full'/f'{i:03d}.png')),opacity(i),blank,1.-opacity(i),0))
    for path,labels in [(pictures[1],False),(panelfiles[1],True)]:
        verify(path,N-cut,labels)

def remux():
    sp.run([ff,'-v','error','-n','-i','review-range.mp4','-c','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart','review709.mp4'],check=True)

def placed():
    backup=here/'before-live.prproj'
    old=contents(backup);new=contents(project)
    def key(j,a,b,path):
        return ('传送门','VideoClipTrack',j,'ClipItems',a*4233600000,b*4233600000,path.name)
    previous=[Path('第八节_桌前减速与随身钟归一_拉近逆时针.mp4'),Path('第八节_桌前减速与随身钟归一_拉近逆时针_场景参数.mov')]
    assert old-new==Counter(key(j,start+cut,end,path) for j,path in enumerate(previous)),old-new
    assert new-old==Counter(key(j,start+cut,end,path) for j,path in enumerate([pictures[1],panelfiles[1]])),new-old
    assert captions(backup)==captions(project) and len(captions(project))==599
    print('clip ranges ok',len(captions(project)),captions(project)[469:473])
    qa=sorted(here.glob('final-*.png'))
    assert len(qa)==19
    montage(qa,'pr.jpg',372,4)
    assert np.array_equal(cv.imread("before-133166.png"),cv.imread("final-133166.png"))
    assert np.array_equal(cv.imread('before-133353.png'),cv.imread('final-133353.png'))
    diff=[]
    for path in qa:
        k=int(path.stem[-6:])-start
        if not cut<=k<N: continue
        img=cv.imread(str(path))
        raw=frame(k)
        delta=cv.absdiff(img,raw)
        diff.append(delta[115:933,325:].mean())
        mask=np.count_nonzero(np.all(img[:110,1550:]>215,axis=2) & np.any(raw[:110,1550:]<172,axis=2))
        if k<=stop-18 or k>=stop-6:assert (mask>1250 if k<stop-6 else mask<130),(k,mask)
    print('max abs mean error PR vs sources',max(diff))
    assert max(diff)<4

def check_video():
    path=here/'review709.mp4'
    if not path.exists():path=preview
    verify(path,lead+N-cut)
    info=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_entries','frame=best_effort_timestamp_time',path]))
    t=np.array([float(f['best_effort_timestamp_time']) for f in info['frames']])
    assert len(t)==lead+N-cut and np.max(abs(t-np.arange(lead+N-cut)/60))<1e-5
    proc=sp.Popen([ff,'-v','error','-xerror','-i',path,'-vf','scale=480:270:in_color_matrix=bt709:out_range=pc:flags=area,format=bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
    thumbs=np.frombuffer(proc.stdout.read(),np.uint8).reshape(-1,270,480,3)
    assert proc.wait()==0 and len(thumbs)==lead+N-cut
    diff=np.array([cv.absdiff(a,b).mean() for a,b in zip(thumbs,thumbs[1:])])
    print('review brightness',thumbs.mean((1,2,3)).min(),'cut',diff[lead-1],'peak change',diff.max(),np.argmax(diff)-lead+1)
    # The moving shot cuts while the camera is still approaching the table.
    adjacent=[cv.absdiff(thumbs[i-1,:233],thumbs[i,:233]).mean() for i in range(lead-4,lead+5)]
    assert abs(adjacent[4]-np.median(adjacent))<.5
    assert cv.absdiff(cv.imread('before-133167.png'),cv.imread('final-133167.png')).mean()<1.
    assert diff.max()<17 and thumbs.mean((1,2,3)).min()>35
    results=[]
    for file in sorted(here.glob('final-*.png'))[:-1]:
        i=int(file.stem.split('-')[-1])-start-cut+lead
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

