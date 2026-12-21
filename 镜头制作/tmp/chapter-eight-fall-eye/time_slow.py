from pathlib import Path
import gzip,sys,os,shutil,json
from lxml import etree as X
w=Path(__file__).resolve().parent/'slow'
root=w.parents[2]
os.chdir(root)
sys.path.insert(0,str(root/'tmp/chapter-six-intuition'))
from captions import captions
T=4233600000
start=133717;mark=134167;delta=120
project=root/'剪辑/传送门.prproj';srt=root/'剪辑/传送门_字幕.srt'
def shift(items):
    old,=[(l,r,text) for l,r,text in items if l==start]
    assert old[1]==mark and '门间下落' in old[2]
    return [(l+(delta if l>=mark else 0),r+(delta if l>=start else 0),t) for l,r,t in items]
def stamp(f):
    ms=(f*1000+30)//60
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def srt_bytes(items):
    return ('\r\n\r\n'.join(f'{i+1}\r\n{stamp(a)} --> {stamp(b)}\r\n{t}' for i,(a,b,t) in enumerate(items))+'\r\n').encode('utf-8-sig')
def stage():
    original=project.read_bytes()
    old_srt=srt.read_bytes()
    items=captions(project)
    want=shift(items)
    assert len(items)==530 and all(x[1]==y[0] for x,y in zip(want[476:],want[477:]))
    assert old_srt==srt_bytes(items) or old_srt==srt_bytes(items).replace('约2.01秒后'.encode(),'xxx秒后'.encode())
    x=X.fromstring(gzip.decompress(original))
    ids={i.get('ObjectID'):i for i in x if i.get('ObjectID')}
    seq,=[i for i in x.findall('Sequence') if i.findtext('Name')=='传送门']
    track,=x.findall('CaptionDataClipTrack')
    refs=track.findall('.//ClipItems/TrackItems/TrackItem')
    assert len(refs)==len(items)
    for ref,(l,r,text),(nl,nr,nt) in zip(refs,items,want):
        if l<start:continue
        it=ids[ref.get('ObjectRef')]
        assert int(it.findtext('.//Start'))==l*T and int(it.findtext('.//End'))==r*T
        it.find('.//Start').text=str(nl*T)
        it.find('.//End').text=str(nr*T)
        if l==start:
            sub=ids[it.find('.//SubClip').get('ObjectRef')]
            clip=ids[sub.find('Clip').get('ObjectRef')]
            assert clip.findtext('.//InPoint')=='0' and int(clip.findtext('.//OutPoint'))==T*(r-l)
            clip.find('.//OutPoint').text=str(T*(nr-nl))
    for n in x.xpath('./AudioSequenceSource|./VideoSequenceSource'):
        if n.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
            dur=n.find('OriginalDuration')
            if dur is not None and int(dur.text)<want[-1][1]*T:dur.text=str(want[-1][1]*T)
    zoom=seq.find('Node/Properties/Monitor.ProgramZoomOut')
    if zoom is not None and zoom.text==str(items[-1][1]*T):zoom.text=str(want[-1][1]*T)
    out=w/'staged.prproj'
    out.write_bytes(gzip.compress(X.tostring(x,encoding='UTF-8',xml_declaration=True),compresslevel=4,mtime=0))
    assert captions(out)==want
    old=X.fromstring(gzip.decompress(original))
    assert len(x)==len(old)
    changes=[a.tag for a,b in zip(x,old) if X.tostring(a)!=X.tostring(b)]
    assert set(changes)<=set(('CaptionDataClipTrackItem','TranscriptClip','AudioSequenceSource','VideoSequenceSource','Sequence'))
    assert changes.count('CaptionDataClipTrackItem')==54 and changes.count('TranscriptClip')==1
    print('Timing verified',want[476],want[477],want[-1],flush=True)
    (w/'staged.srt').write_bytes(srt_bytes(want))
    (w/'captions.json').write_text(json.dumps(want,ensure_ascii=False),'utf8')
    if '--put' in sys.argv:
        assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
        assert project.read_bytes()==original and old_srt==srt.read_bytes()
        assert not (w/'before-timing.prproj').exists()
        shutil.copy2(project,w/'before-timing.prproj');shutil.copy2(srt,w/'before-timing.srt')
        assert (w/'before-timing.prproj').read_bytes()==original
        os.replace(out,project)
        os.replace(w/'staged.srt',srt)
        print('Applied',flush=True)
if __name__=='__main__':stage()
