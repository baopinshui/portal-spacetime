import gzip
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image,ImageDraw
import numpy as np
from finish import w,root,cuts,edits,start

T=4233600000
def tracks(path):
    xml=ET.fromstring(gzip.decompress(path.read_bytes()))
    ids={e.get('ObjectID'):e for e in xml}
    uids={e.get('ObjectUID'):e for e in xml}
    result={}
    for seq in xml.findall('Sequence'):
        for group in seq.findall('TrackGroups/TrackGroup/Second'):
            for ref in ids[group.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                tr=uids[ref.get('ObjectURef')]
                for kind in ['ClipItems','TransitionItems']:
                    items=[]
                    for r in tr.findall('.//'+kind+'/TrackItems/TrackItem'):
                        item=ids[r.get('ObjectRef')]
                        ti=item.find('.//TrackItem')
                        block=item.find('.//BlockVectorItem')
                        items.append((int(ti.findtext('Start'))//T,int(ti.findtext('End'))//T,None if block is None else ids[block.get('ObjectRef')].findtext('FormattedTextData')))
                    result[seq.findtext('Name'),tr.tag,ref.get('Index'),kind]=items
    return result

before=tracks(w/'before.prproj')
now=tracks(root/'剪辑/传送门.prproj')
video=('传送门','VideoClipTrack','0','ClipItems')
assert now[video][-10:]==[(a,b,None) for a,b,_ in edits]
del now[video][-10:]
assert now==before
captions=now['传送门','CaptionDataClipTrack','0','ClipItems']
assert cuts==[a for a,b,_ in captions if start<=a<=77821]

from finish import film
import io
def view(im):
    return np.asarray(im.convert('RGB').crop((0,0,1920,928)).resize((480,232)),float)
samples=[0,191,337,715,911,1190,1650,1741,1825,1931,2050,2251,2420,2575,2765,2855]
for k in samples:
    with Image.open(w/f'pr-{start+k}.png') as shot,Image.open(io.BytesIO(film(k))) as expected:
        delta=np.abs(view(shot)-view(expected)).mean()
        assert delta<4.8,(k,delta)
grid=Image.new('RGB',(1280,480),(23,29,32))
for i,k in enumerate([337,911,1825,2050,2420,2765]):
    with Image.open(w/f'pr-{start+k}.png') as shot:
        shot=shot.convert('RGB').resize((426,240),Image.Resampling.LANCZOS)
        grid.paste(shot,(426*(i%3),240*(i//3)))
grid.save(w/'同步运动与桌面重叠实帧.jpg',quality=95)
print('Verified 10 video cuts, all caption/transition timings, 16 Premiere frames.')
