from pathlib import Path
import gzip,xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from encode import w,root,start,cuts
from captions import captions

# Compare every track item, allowing only the three new video intervals.
def track_rows(path):
    tree=E.fromstring(gzip.decompress(path.read_bytes()))
    ids={x.get('ObjectID'):x for x in tree}
    uids={x.get('ObjectUID'):x for x in tree}
    rows=[]
    for seq in tree.findall('Sequence'):
        for g in seq.findall('TrackGroups/TrackGroup/Second'):
            for t in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                tr=uids[t.get('ObjectURef')]
                for tag in ('ClipItems','TransitionItems'):
                    for ref in tr.findall('.//'+tag+'/TrackItems/TrackItem'):
                        data=ids[ref.get('ObjectRef')].find('.//TrackItem')
                        rows.append((seq.findtext('Name'),tr.tag,t.get('Index'),tag,
                                     int(data.findtext('Start') or 0),int(data.findtext('End'))))
    return sorted(rows)
def rgb(path):
    return np.asarray(Image.open(path).convert('RGB').crop((0,0,1920,925)).resize((480,231)),float)
before=w/'before.prproj';after=root/'剪辑/传送门.prproj'
rows=track_rows(after)
for a,b,n in cuts:rows.remove(('传送门','VideoClipTrack','0','ClipItems',(start+a)*4233600000,(start+b)*4233600000))
assert rows==track_rows(before)
cap=captions(after);assert cap==captions(before)
assert any(x[1]==start for x in cap) and any(x[0]==start+393 for x in cap)
assert all(b<=start or a>=start+393 for a,b,_ in cap)
frames=sorted(w.glob('pr-*.png'))
assert len(frames)==18,len(frames)
errs=[]
for f in frames:
    k=int(f.stem[3:])-start
    expected=w/'delivery'/f'f{k:04d}.jpg' if k>=0 else w.parent/'chapter-five-matched-motion/old/f2855.jpg'
    delta=abs(rgb(f)-rgb(expected)).mean()
    assert delta<5.5,(k,delta)
    errs.append(delta)
print(len(frames),'Premiere frames verified, max mean channel error:',round(max(errs),3))
print(len(cap),'subtitle intervals and all existing track items preserved')
