from pathlib import Path
import gzip,xml.etree.ElementTree as ET
import sys,io
from PIL import Image,ImageDraw
import numpy as np
from delivery import w,prior,rows,film

root=w.parents[1]
start=74965
frames=[74964,74965,75302,75488,75502,75520,75521,75810,75811,75965,76024,76228,76355,76500,76683,76706,76792,76865,76896,76897]
proof=(prior/'proof.jsx').read_text('utf-8-sig').replace(prior.name,w.name)
i=proof.index('var frames=[');j=proof.index(';',i)
(w/'proof.jsx').write_text(proof[:i]+'var frames='+str(frames)+proof[j:],'utf8')

def tracks(path):
    tree=ET.fromstring(gzip.decompress(path.read_bytes()))
    ids={e.get('ObjectID'):e for e in tree}
    uids={e.get('ObjectUID'):e for e in tree}
    items=[]
    for seq in tree.findall('Sequence'):
        for g in seq.findall('TrackGroups/TrackGroup/Second'):
            for ref in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                tr=uids[ref.get('ObjectURef')]
                for k in ('ClipItems','TransitionItems'):
                    for r in tr.findall('.//'+k+'/TrackItems/TrackItem'):
                        data=ids[r.get('ObjectRef')];ti=data.find('.//TrackItem')
                        block=data.find('.//BlockVectorItem')
                        items.append((seq.findtext('Name'),tr.tag,ref.get('Index'),k,ti.findtext('Start'),ti.findtext('End'),
                                      None if block is None else ids[block.get('ObjectRef')].findtext('FormattedTextData')))
    return items

if '--prepare' not in sys.argv:
    assert tracks(w/'before.prproj')==tracks(root/'剪辑/传送门.prproj')
    def sample(im):
        return np.asarray(im.convert('RGB').crop((0,0,1920,925)).resize((480,231)),float)
    worst=0
    for n in frames:
        got=Image.open(w/f'pr-{n}.png')
        k=n-start
        if n in (74964,76897):
            expected=Image.open(prior/f'pr-{n}.png') if n==74964 else Image.open(prior/'desk'/f'f{k:04d}.jpg')
        else:
            expected=Image.open(io.BytesIO(film(k)))
        error=abs(sample(got)-sample(expected)).mean()
        assert error<4.8,(n,error)
        worst=max(worst,error)
    out=Image.new('RGB',(1440,270))
    for i,n in enumerate([75965,76228,76500]):
        out.paste(Image.open(w/f'pr-{n}.png').convert('RGB').resize((480,270),Image.Resampling.LANCZOS),(480*i,0))
    out.save(w/'双门竖轴转动实帧.jpg',quality=95)
    print('Timeline and captions preserved;',len(frames),'Premiere frames verified. Mean channel error max',round(worst,2))
