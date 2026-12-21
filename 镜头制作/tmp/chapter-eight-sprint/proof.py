from pathlib import Path
import sys,os,json,gzip
from lxml import etree as X
w=Path(__file__).resolve().parent
os.chdir(w.parents[1])
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
project=Path('剪辑/传送门.prproj')
T=4233600000
old=captions(project)
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={i.get('ObjectID'):i for i in root if i.get('ObjectID')}
def ir(t):return t.findall('.//ClipItems/TrackItems/TrackItem')
def frames(it):return int(it.findtext('.//Start') or 0)//T,int(it.findtext('.//End'))//T
from finish import pic,overlay,start,N,preview,ff,probe,verify,lead
import numpy as np,cv2 as cv,subprocess as sp
def check():
    assert old==captions(w/'before-live.prproj')
    assert [a for a,b,t in old[475:478]]==[134317,134582,135042]
    original=X.fromstring(gzip.decompress((w/'before-live.prproj').read_bytes()))
    oldids={a.get('ObjectID'):a for a in original if a.get('ObjectID')}
    def videos(x,ref):
        for j,tr in enumerate(x.findall('VideoClipTrack')):
            for r in ir(tr):
                it=ref[r.get('ObjectRef')]
                sub=ref[it.find('.//SubClip').get('ObjectRef')]
                cl=ref[sub.find('Clip').get('ObjectRef')]
                yield (j,*frames(it),sub.findtext('Name'),int(cl.findtext('.//InPoint') or 0),int(cl.findtext('.//OutPoint') or 0))
    got=list(videos(root,ids));prior=list(videos(original,oldids))
    fresh=[a for a in got if a[1]==start]
    print('installed',fresh)
    assert len(fresh)==2 and {a[3] for a in fresh}=={pic.name,overlay.name}
    assert all(a[2]==start+N and a[4:]==(0,T*N) for a in fresh)
    before=[v for v in prior if v[1]!=start]
    assert len(prior)==len(got) and [v[:3]+v[4:] for v in prior if v[1]==start]==[v[:3]+v[4:] for v in fresh]
    assert [v for v in got if v[1]!=start]==before
    print('intact',len(before),'caption count',len(old))
def watch():
    path=w/'review-range.mp4'
    info=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_streams',path]))['streams'][0]
    print([info.get(n) for n in ('nb_frames','width','height','avg_frame_rate','color_space','pix_fmt','start_time')])
    assert int(info['nb_frames'])==lead+N
    out=w/'review709.mp4'
    sp.run([ff,'-v','error','-xerror','-y','-i',path,'-map','0:v:0','-c:v','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out],check=True)
    verify(out,N+lead)
    files={int(f.stem.split('-')[1])-start+lead:f for f in w.glob('final-*.png')}
    proc=sp.Popen([ff,'-v','error','-xerror','-i',out,'-vf','scale=480:270:in_color_matrix=bt709:out_range=pc:flags=area,format=bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
    dif=[];ref=[];bright=[]
    for k in range(N+lead):
        thumb=np.frombuffer(proc.stdout.read(480*270*3),np.uint8).reshape(270,480,3)
        if k in files:
            dst=cv.resize(cv.imread(str(files[k])),(480,270),interpolation=cv.INTER_AREA)
            v=cv.absdiff(thumb,dst)
            ref.append([v.mean(),v[245:260].mean(),v[:111].mean()])
        if k:dif.append(cv.absdiff(thumb,prev).mean())
        prev=thumb;bright.append(thumb.mean())
    assert proc.wait()==0
    print('peak differences to PR frames, subtitles & parameters',np.max(ref,axis=0),'cut',dif[59],'peak',max(dif),'min brightness',min(bright))
    assert (np.max(ref,axis=0)<[5,7,7]).all() and max(dif)<48 and min(bright)>35 and dif[lead-1]<6 and max(dif[lead+130:lead+264])<1.8
    assert not preview.exists()
    out.rename(preview)
if __name__=='__main__':
    check()
    if 'watch' in sys.argv:watch()
