from pathlib import Path
import json,re,sys,gzip
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
base=w.parent/'chapter-six-multiple'
sys.path.insert(0,str(base))
import media

original=media.cuts
media.cuts=[[a,b,n[:-4]+'_实时计数.mp4'] for a,b,n in original]
rays=json.loads((base/'rays.json').read_text('utf8'))['rays']
frames=json.loads((base/'route.json').read_text('utf8'))['frames']
def expected(frame):
    t=frame['sourceT']
    return [str(sum(e['end']<=t for e in ray['events'])) for ray in rays if t>=ray['pts'][0][0]]
changes={next(i for i,f in enumerate(frames) if f['sourceT']>=e['end']) for ray in rays for e in ray['events']}
checks=sorted({-1,0,146,170,316,317,450}|changes|{i-1 for i in changes})
program=w/'program';program.mkdir(exist_ok=True)
def prepare():
    actual=json.loads((base/'counts-rendered.json').read_text())
    assert actual==[expected(frame) for frame in frames]
    assert actual[146]==['0']*6 and actual[-1]==list('123456')
    edits=[[a,b,old,new] for (a,b,old),(_,_,new) in zip(original,media.cuts)]
    (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
    relink=(w.parent/'chapter-six-marker-occlusion/relink.jsx').read_text('utf-8-sig').replace('chapter-six-marker-occlusion',w.name)
    (w/'relink.jsx').write_text(relink,'utf-8-sig')
    media.media()
    s=(base/'proof.jsx').read_text('utf-8-sig').replace((base/'program').as_posix(),program.as_posix())
    s=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([media.start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')
    print('All 451 rendered counter states match the 21 reflection events.')
def verify():
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    ns=dict(gzip=gzip,E=ET,Image=Image,np=np)
    exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    project=w.parents[1]/'剪辑/传送门.prproj'
    assert ns['track_rows'](project)==ns['track_rows'](w/'before.prproj')
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    assert captions(project)==captions(w/'before.prproj')
    for k in checks:
        f=program/f'pr-{media.start+k}.png'
        ref=(base/'composite'/f'f{k:04d}.jpg') if k>=0 else media.prev
        assert np.abs(ns['rgb'](ref)-ns['rgb'](f)).mean()<4
    im=Image.new('RGB',(1280,720))
    for i,k in enumerate([170,317,362,450]):
        frame=media.image(program/f'pr-{media.start+k}.png').resize((640,360),Image.Resampling.LANCZOS)
        im.paste(frame,(640*(i%2),360*(i//2)))
    im.save(base/'薄门反射实帧.jpg',quality=95)
    print(len(checks),'Premiere frames checked including both sides of every increment.')
if __name__=='__main__':{'prepare':prepare,'preview':media.preview,'verify':verify}[sys.argv[1]]()
