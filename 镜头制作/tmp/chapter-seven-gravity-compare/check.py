import gzip
import json
import os
import subprocess as sp
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from compose import w,root,ff,probe,read_one,count,media,names,library,start,end

sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions


def tracks(path):
    tree=ET.fromstring(gzip.decompress(path.read_bytes()))
    ids={x.get('ObjectID'):x for x in tree}
    uids={x.get('ObjectUID'):x for x in tree}
    rows=Counter()
    for seq in tree.findall('Sequence'):
        for group in seq.findall('TrackGroups/TrackGroup/Second'):
            for ref in ids[group.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                track=uids[ref.get('ObjectURef')]
                for kind in ['ClipItems','TransitionItems']:
                    for item in track.findall('.//'+kind+'/TrackItems/TrackItem'):
                        obj=ids[item.get('ObjectRef')]
                        tr=obj.find('.//TrackItem')
                        sub=obj.find('.//SubClip')
                        name=ids[sub.get('ObjectRef')].findtext('Name') if sub is not None and sub.get('ObjectRef') else ''
                        rows[(seq.findtext('Name'),track.tag,ref.get('Index'),kind,int(tr.findtext('Start') or 0),int(tr.findtext('End')),name)]+=1
    return rows


project=root/'剪辑/传送门.prproj'
before=w/'编辑前.prproj'
original,saved=tracks(before),tracks(project)
new=list((saved-original).elements())
assert not original-saved and len(new)==3,new
edit=json.loads((w/'edits.json').read_text('utf8'))
assert sorted((int(track),a//4233600000,b//4233600000,name) for _,kind,track,_,a,b,name in new if kind=='VideoClipTrack')==sorted((v,a,b,name) for a,b,name,_,v in edit),new
assert captions(before)==captions(project)
assert any((a,b)==(start,123416) for a,b,text in captions(project))
scene=json.loads((library/'第七节_无限下落_重力侧静止双门.scene.json').read_text('utf8'))
assert scene['settings']['doppler'] and scene['settings']['colorShift']
assert abs(scene['mouths'][1]['center'][1]-scene['mouths'][0]['center'][1]-8)<1e-10

review=w/'review.mp4'
probe(review,count)
def rgba(path,k):
    raw=sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',path,'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','-'])
    return Image.frombytes('RGBA',(1920,1080),raw)
def reduced(im):
    return np.array(im.convert('RGB').crop((0,0,1920,926)).resize((480,232),Image.Resampling.BOX),float)
errors=[]
for k in [0,43,84,150,203,304,464,620]:
    ref=read_one(media/names[0],k).convert('RGBA')
    ref.alpha_composite(rgba(media/names[1],k))
    if k<46:ref.alpha_composite(rgba(media/names[2],k))
    shown=read_one(review,k)
    err=np.abs(reduced(ref)-reduced(shown)).mean()
    assert err<5,(k,err)
    errors.append(round(err,2))
# Across the cut, the foreground advances by exactly one native video frame.
prev=read_one(w.parent/'chapter-seven-gravity-intro/review.mp4',342)
first=read_one(review,0)
seam=np.abs(reduced(prev)-reduced(first)).mean()
assert seam<9,seam
out=root/'视频输出/匀加速双门与重力对照.mp4'
if not out.exists():os.link(review,out)
assert os.path.samefile(review,out)
print('saved timeline +621 frames, captions identical, frame errors',errors,'cut',round(seam,2))
