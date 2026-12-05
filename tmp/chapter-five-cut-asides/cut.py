from pathlib import Path
from collections import Counter
import gzip, base64, shutil, os, sys
from lxml import etree as ET

w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import get, dec, T, project, srt

def prepare(live,subtitle_file):
    root=ET.fromstring(gzip.decompress(live.read_bytes()))
    ids={e.get('ObjectID'):e for e in root if e.get('ObjectID')}
    seq=next(s for s in root.findall('Sequence') if s.findtext('Name')=='传送门')
    parent=root.find('CaptionDataClipTrack').find('.//TrackItems')
    refs=list(parent)
    rows=get(live)
    texts=[dec(base64.b64decode(r[2])) for r in rows]
    assert len(rows)==490 and len(refs)==len(rows)
    oldSrt=subtitle_file.read_text('utf-8-sig').strip().split('\n\n')
    assert [b.splitlines()[2] for b in oldSrt]==texts
    a,b=265,269
    assert texts[a].startswith('比如，我们需要合适的坐标变形') and texts[b-1]=='出于对称性，我选择了门各自的几何中心的固有时。' and texts[b]=='但是，物理图像的描述是准确的。'
    delta=int(rows[b][0])-int(rows[a][0])
    assert delta==1254*T and int(rows[b][1])-delta==74965*T and int(rows[a-1][1])==74765*T
    # Retire only the four caption items and their newly unreferenced private records.
    dead=[]
    for ref in refs[a:b]:
        dead.append(ref.get('ObjectRef'));parent.remove(ref)
    hits=Counter(n.get('ObjectRef') for n in root.iter() if n.get('ObjectRef'))
    tags={'CaptionDataClipTrackItem','DataComponentChain','SubClip','DataClip','Block'}
    while dead:
        key=dead.pop()
        obj=ids[key]
        if hits[key] or obj.tag not in tags:continue
        for n in obj.iter():
            child=n.get('ObjectRef')
            if child:
                hits[child]-=1
                if not hits[child]:dead.append(child)
        root.remove(obj)
    for i,ref in enumerate(refs[b:],a):
        item=ids[ref.get('ObjectRef')]
        ref.set('Index',str(i))
        for tag in ('Start','End'):
            node=item.find('.//'+tag);node.text=str(int(node.text)-delta)
    oldend=int(rows[-1][1]);newend=oldend-delta
    prop=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
    if prop is not None and prop.text==str(oldend):prop.text=str(newend)
    fresh=w/'edited.prproj'
    fresh.write_bytes(gzip.compress(ET.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
    expected=rows[:a]+[(str(int(x)-delta),str(int(y)-delta),v) for x,y,v in rows[b:]]
    assert get(fresh)==expected
    def stamp(ticks):
        ms=(int(ticks)//T*1000+30)//60
        return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    cues=[f'{i+1}\r\n{stamp(x)} --> {stamp(y)}\r\n{t}' for i,((x,y,_),t) in enumerate(zip(expected,texts[:a]+texts[b:]))]
    out=w/'edited.srt'
    out.write_bytes(('\r\n\r\n'.join(cues)+'\r\n').encode('utf-8-sig'))
    return fresh,out

if __name__=='__main__':
    staged=prepare(project,srt)
    if '--install' in sys.argv:
        originals=[project,srt]
        for f in originals:
            backup=w/('before-caption-'+f.name)
            assert not backup.exists()
            shutil.copy2(f,backup)
        for src,dst in zip(staged,originals):
            os.replace(src,dst)
    print('486 captions. Ripple: 1254 frames. New exclusive end of shot: 74965.')
