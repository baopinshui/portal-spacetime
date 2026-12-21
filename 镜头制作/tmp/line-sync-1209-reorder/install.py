from pathlib import Path
from collections import Counter
import os, shutil, json, gzip
from lxml import etree as X

w=Path(__file__).resolve().parent
base=w.parents[1]
p=base/'剪辑/传送门.prproj'; manuscript=base/'讲稿.docx'
source=base/'讲稿_一行一屏.docx'
changes=json.loads((w/'sync.json').read_text('utf8'))
T=4233600000
def inventory(path):
    xml=X.fromstring(gzip.decompress(path.read_bytes()))
    ids={n.get('ObjectID'):n for n in xml if n.get('ObjectID')}
    uids={n.get('ObjectUID'):n for n in xml if n.get('ObjectUID')}
    state={}
    for seq in xml.findall('Sequence'):
        for group in seq.findall('TrackGroups/TrackGroup/Second'):
            for k in ids[group.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                tr=uids[k.get('ObjectURef')]
                if tr.tag=='CaptionDataClipTrack':continue
                for ref in tr.findall('.//TrackItems/TrackItem'):
                    item=ids[ref.get('ObjectRef')]; ti=item.find('.//TrackItem')
                    link=item.find('.//SubClip')
                    clip=ids[ids[link.get('ObjectRef')].find('Clip').get('ObjectRef')] if link is not None else None
                    a=int(ti.findtext('Start') or 0);b=int(ti.findtext('End'))
                    inp=int(clip.findtext('.//InPoint') or 0) if clip is not None else None
                    out=int(clip.findtext('.//OutPoint') or 0) if clip is not None else None
                    state[item.get('ObjectID')]=(seq.get('ObjectUID'),tr.tag,k.get('Index'),a,b,inp,out)
    return state

initial=inventory(p); final=inventory(w/'staged.prproj')
assert final.keys()==initial.keys()
modified={i for i in final if final[i]!=initial[i]}
assert modified=={r['id'] for r in changes['video']}
for r in changes['video']:
    s,i=final[r['id']],initial[r['id']]
    assert s[:3]==i[:3] and s[3:]==(r['x']*T,r['y']*T,i[5],i[6]-r['trim']*T)
for file in (p,manuscript,source):
    assert file.read_bytes()==(w/('before-'+file.name)).read_bytes()
for staged,target in [(w/'讲稿.docx',manuscript),(w/'staged.prproj',p)]:
    temp=w/('install-'+target.name);shutil.copy2(staged,temp);os.replace(temp,target)
    assert target.read_bytes()==staged.read_bytes()
print('Installed and reread D manuscript/project. Track changes:',dict(Counter(r['track'] for r in changes['video'])))
