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
if __name__=='__main__':check()
