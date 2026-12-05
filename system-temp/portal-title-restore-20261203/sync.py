from pathlib import Path
import gzip,collections
from lxml import etree as E
F=4233600000
D=Path('C:/Users/bcy00/AppData/Local/Temp/portal-title-restore-20261203')
P=Path('剪辑/传送门.prproj')
def parse(data):return E.fromstring(gzip.decompress(data))
def rmap(r):
 ids={e.get('ObjectID'):e for e in r if e.get('ObjectID')};uids={e.get('ObjectUID'):e for e in r if e.get('ObjectUID')}
 s=next(x for x in r.findall('Sequence') if x.findtext('Name')=='传送门')
 tracks={}
 for v in s.findall('TrackGroups/TrackGroup/Second'):
  for t in ids[v.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
   tr=uids[t.get('ObjectURef')]
   for b in ('ClipItems','TransitionItems'):
    items=[ids[ref.get('ObjectRef')] for ref in tr.findall('.//'+b+'/TrackItems/TrackItem')]
    tracks[(tr.tag,int(t.get('Index')),b)]=items
 return ids,s,tracks
def times(item):
 t=item.find('.//TrackItem')
 return (int(t.findtext('Start')),int(t.findtext('End')))
def source(ids,item):
 link=item.find('.//SubClip')
 if link is None:return item.findtext('.//DisplayName'),None,None
 sub=ids[link.get('ObjectRef')];clip=ids[sub.find('Clip').get('ObjectRef')].find('Clip')
 return sub.findtext('Name'),clip.findtext('InPoint'),clip.findtext('OutPoint')
baseline=(D/'live-before.prproj').read_bytes()
original=parse(baseline);oid,osq,ot=rmap(original)
data=P.read_bytes()
r=parse(data);ids,seq,tr=rmap(r)
import hashlib,os,sys,tempfile
def identity(idmap,x):
    sub=x.find('.//SubClip')
    if sub is None: return ('trans',x.findtext('.//MatchName'))
    sub=idmap[sub.get('ObjectRef')];clip=idmap[sub.find('Clip').get('ObjectRef')].find('.//Clip')
    block=x.find('.//BlockVectorItem')
    cap=idmap[block.get('ObjectRef')].findtext('FormattedTextData') if block is not None else None
    return (sub.findtext('Name'),sub.find('MasterClip').get('ObjectURef'),clip.findtext('InPoint'),clip.findtext('OutPoint'),clip.findtext('PlaybackSpeed'),cap)
cut,delta=3176*F,-44*F
assert ot.keys()==tr.keys()
changed=collections.Counter()
for key,group in tr.items():
    assert len(group)==len(ot[key])
    for now,old in zip(group,ot[key]):
        a,b=times(old);x,y=times(now)
        assert not a<cut<b,(key,a//F,b//F)
        title=key==('VideoClipTrack',1,'ClipItems') and a==cut
        if title:
            assert identity(ids,now)[0]=='片名_撞镜居中与右上移位.mov'
            assert identity(ids,now)[2:4]==('0',str(260*F)) and (x,y)==(cut,cut+260*F)
            continue
        assert identity(ids,now)==identity(oid,old),(key,a//F)
        wanted=(a+delta,b+delta) if a>=cut else (a,b)
        assert (x,y) in ((a,b),wanted)
        if (x,y)!=wanted:
            t=now.find('.//TrackItem')
            t.find('Start').text=str(wanted[0]);t.find('End').text=str(wanted[1])
            changed[key]+=1
        assert times(now)==wanted
for key in ('MZ.InPoint','MZ.OutPoint','MZ.WorkInPoint','MZ.WorkOutPoint','Monitor.ProgramZoomIn','Monitor.ProgramZoomOut'):
    o=osq.find('Node/Properties/'+key); n=seq.find('Node/Properties/'+key)
    if o is not None and n is not None and int(o.text)>=cut:
        assert int(n.text) in (int(o.text),int(o.text)+delta)
        n.text=str(int(o.text)+delta)
def sources(rr,ss):
    return {o.tag:o.find('OriginalDuration') for o in rr if o.tag in ('VideoSequenceSource','AudioSequenceSource') and o.find('SequenceSource/Sequence').get('ObjectURef')==ss.get('ObjectUID')}
before=sources(original,osq)
for kind,end in sources(r,seq).items():
    v=int(before[kind].text); assert int(end.text) in (v,v+delta)
    end.text=str(v+delta)
text=E.tostring(r,encoding='UTF-8',xml_declaration=True)
out=gzip.compress(text,mtime=0)
assert len(parse(out))==len(r)
if '--install' in sys.argv:
    (D/'before-sync.prproj').write_bytes(data)
    assert P.read_bytes()==data
    with tempfile.NamedTemporaryFile(dir=P.parent,suffix='.tmp',delete=False) as h:
        name=h.name;h.write(out);h.flush();os.fsync(h.fileno())
    os.replace(name,P)
else: (D/'prepared.prproj').write_bytes(out)
print('verified timeline',changed, 'frames', [(key,max(times(i)[1]//F for i in group)) for key,group in tr.items() if group])

