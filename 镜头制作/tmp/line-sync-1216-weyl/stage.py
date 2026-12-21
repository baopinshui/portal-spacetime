from pathlib import Path
import sys,os,uuid,gzip,base64,shutil
w=Path.cwd()/'tmp/line-sync-1216-weyl'
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *
w=Path.cwd()/'tmp/line-sync-1216-weyl'
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
from words import check,save_json
old=captions(project)
assert len(old)==531 and old==list(zip(starts,ends,caps))
assert captions(w/'before-传送门.prproj')==old
want_text=check(w/source.name,w/full.name)
def srtbytes(seq):
 def stamp(f):
  ms=(f*1000+30)//60
  return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
 return ('\r\n\r\n'.join(f'{i+1}\r\n{stamp(a)} --> {stamp(b)}\r\n{t}' for i,(a,b,t) in enumerate(seq))+'\r\n').encode('utf-8-sig')
assert srtbytes(old)==srt.read_bytes()==(w/('before-'+srt.name)).read_bytes()
def tc(n):return f'{n//216000:02}:{n//3600%60:02}:{n//60%60:02}:{n%60:02}'
# Source indices and destination indices are one-based throughout this table.
source_map=[*range(1,435),None,496,497,498,None,None,499,None,None,*range(500,511),*([None]*63),*range(435,496),*range(511,532)]
assert len(source_map)==599 and sorted(i for i in source_map if i)==list(range(1,532))
timing=[];want=[];clock=Fraction(0);head=0
text_diffs=[]
for j,(n,tx) in enumerate(zip(source_map,want_text),1):
 if n is not None:
  a,b,prior=old[n-1]
  if n<=434:head=a
  if n==438:head+=a-old[n-2][1]
  dur=b-a
  if prior!=tx:text_diffs.append((j,n,prior,tx))
 else:
  t=clock
  clock+=Fraction(round(width(tx)*2)*150,23)+30
  dur=floor(clock+Fraction(1,2))-floor(t+Fraction(1,2))
 timing.append((head,head+dur));want.append((head,head+dur,tx))
 head+=dur
assert [n for j,n,a,b in text_diffs]==[195,199,204,248,292,307,338,381,397,428,496,498,499,509,471,482,487,528],text_diffs
assert timing[:434]==list(zip(starts,ends))[:434]
assert head==ends[-1]+round(clock)
assert [(i+1,timing[i][0]-timing[i-1][1]) for i in range(434,599) if timing[i][0]!=timing[i-1][1]]==[(521,330)]
assert all(timing[j][1]-timing[j][0]==ends[n-1]-starts[n-1] for j,n in enumerate(source_map) if n)
assert all(timing[j][1]>timing[j][0] and timing[j][0]>=timing[j-1][1] for j in range(1,len(timing)))
shift={n:timing[j][0]-starts[n-1] for j,n in enumerate(source_map) if n}
assert len(set(shift[i] for i in range(435,496)))==len(set(shift[i] for i in range(500,511)))==1
assert shift[511]==round(clock)
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')}
uid={v.get('ObjectUID'):v for v in root if v.get('ObjectUID')}
seq=next(v for v in root.findall('Sequence') if v.findtext('Name')=='传送门')
tracks=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
def item(r):return ids[r.get('ObjectRef')]
def ir(t):return t.findall('.//ClipItems/TrackItems/TrackItem')
def frames(it):return (int(it.findtext('.//Start') or 0)//T, int(it.findtext('.//End'))//T)
def subclip(it):return item(it.find('.//SubClip'))
def clip(it):return item(subclip(it).find('Clip'))
def name(it):return subclip(it).findtext('Name')
vts=[t for t in tracks if t.tag=='VideoClipTrack']
ct,=[t for t in tracks if t.tag=='CaptionDataClipTrack']
cr=ir(ct)

assert len(cr)==531
def nodes(ref):
 it=item(ref)
 return it,item(it.find('.//Components')),subclip(it),clip(it),item(it.find('.//BlockVectorItem'))
assert [frames(item(r)) for r in cr]==list(zip(starts,ends))
def clone(ref):
 group=copy.deepcopy(nodes(ref)); first=max(map(int,ids))+1
 remap={n.get('ObjectID'):str(first+i) for i,n in enumerate(group)}
 for n in group:
  n.set('ObjectID',remap[n.get('ObjectID')]);ids[n.get('ObjectID')]=n
  for sub in n.iter():
   if sub.get('ObjectRef') in remap:sub.set('ObjectRef',remap[sub.get('ObjectRef')])
   if sub.tag=='ClipID':sub.text=str(uuid.uuid4())
  root.append(n)
 new=copy.deepcopy(ref);new.set('ObjectRef',group[0].get('ObjectID'))
 return new
def reword(block,value):
 b=block.find('FormattedTextData');s=base64.b64decode(b.text)
 before=dec(s).encode('utf8');raw=value.encode('utf8')
 if before==raw:return
 i=s.index(before)
 assert s.count(before)==1 and int.from_bytes(s[i-4:i],'little')==len(before) and not any(s[i+len(before):])
 data=bytearray(s[:i-4]+struct.pack('<I',len(raw))+raw+b'\0')
 data.extend(b'\0'*(-len(data)%4));struct.pack_into('<I',data,0,len(data)-12)
 assert dec(data)==value and s[4:i-4]==data[4:i-4]
 b.text=base64.b64encode(data).decode('ascii')
 b.set('BinaryHash',str(uuid.UUID(hashlib.md5(data).hexdigest()[:24]+f'{len(data)+12:08x}')))
def timeitem(it,a,b):
 if frames(it)==(a,b):return
 ti=it.find('.//TrackItem')
 ti.find('Start').text=str(a*T);ti.find('End').text=str(b*T)
target=[cr[n-1] if n else clone(cr[499]) for n in source_map]
cr[0].getparent()[:]=target
for j,(ref,n,(a,b,tx)) in enumerate(zip(target,source_map,want)):
 it,_,_,cl,block=nodes(ref)
 ref.set('Index',str(j))
 timeitem(it,a,b);reword(block,tx)
 if not n:
  assert cl.findtext('.//InPoint')=='0'
  cl.find('.//OutPoint').text=str((b-a)*T)
assert len(set(r.get('ObjectRef') for r in target))==599
remove={
 (1,122743):'第八节_历节动态分镜回顾与回推.mp4',
 (1,123627):'第八节_分镜墙炸开_引力演示定格转清晰.mp4',
 (2,123086):'第八节_核心结论_第五节完整度规.mov',
 (2,123677):'第八节_胡闹广相闪变传送门_炸墙白字落印.mov',
 (3,123403):'第八节_问号变感叹号_与压暗同步消失.mov',
 (1,138904):'第八节_钢块叠化至纸面.mp4',
 (2,138904):'第八节_口袋维度引片淡出.mov',
 (3,139902):'第八节_口袋维度红叉淡出.mov'}
def content(n):return X.tostring(n,encoding='UTF-8')
def vi(it):
 cl=clip(it)
 return [name(it),*frames(it),int(cl.findtext('.//InPoint') or 0)/T,int(cl.findtext('.//OutPoint') or 0)/T]
report=[];vid=[];drop=[];sources=[]
for v,tr in enumerate(vts,1):
 rr=ir(tr);kept=[]
 for r in rr:
  it=item(r);a,b=frames(it);oldline=vi(it)
  if b<=122743:kept.append(r);continue
  assert a>=122743
  if (v,a) in remove:
   assert remove.pop((v,a))==name(it)
   drop.append((v,oldline))
   sources.append(subclip(it).find('MasterClip').get('ObjectURef'))
   continue
  assert 124029<=a<b<=138904 or 140073<=a<b<=143234,(v,a,b,name(it))
  delta=shift[435] if a<138904 else shift[500]
  timeitem(it,a+delta,b+delta)
  kept.append(r);report.append([v,oldline,vi(it)])
 kept.sort(key=lambda t:frames(item(t)))
 rr[0].getparent()[:]=kept
 end=0
 for j,r in enumerate(kept):
  r.set('Index',str(j));it=item(r);a,b=frames(it)
  assert a>=end and b>a,(a,b,v,name(it))
  end=b
  vid.append([v,*vi(it)])
 assert all(frames(item(r))[1]<=122743 for r in tr.findall('.//TransitionItems/TrackItems/TrackItem'))
assert not remove and len(drop)==8 and len(vid)==572
assert len(sources)==len(set(sources))==8
assert set(sources)<=set(n.get('ObjectURef') for n in root.xpath('./ClipProjectItem//MasterClip'))
# Only remove timeline links. All media, bins and source references stay in the project.
assert all(not ir(tr) for tr in tracks if tr.tag=='AudioClipTrack')
for n in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 if n.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
  dur=n.find('OriginalDuration')
  if dur is not None and int(dur.text)<head*T:dur.text=str(head*T)
zoom=seq.find('Node/Properties/Monitor.ProgramZoomOut')
if zoom is not None and zoom.text==str(ends[-1]*T):zoom.text=str(head*T)
def map_frame(f):
 for n,(a,b,txt) in enumerate(old,1):
  if a<=f<b:return f+shift[n]
 if ends[436]<=f<starts[437]:return f+shift[437]
 return f
posfile=w/'position.txt'
pos0=int(posfile.read_text('utf-8-sig')) if '--live' in sys.argv else 124614*T
pos=map_frame(pos0//T)*T+pos0%T
seq.find('Node/Properties/MZ.EditLine').text=str(pos)
(w/'restore.txt').write_text(str(pos),'ascii')
stage=w/'stage.prproj'
stage.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
assert captions(stage)==want
(w/srt.name).write_bytes(srtbytes(want))
save_json('cues.json',want);save_json('order.json',source_map)
save_json('video.json',vid);save_json('moved.json',report);save_json('offtrack.json',drop)
save_json('corrections.json',text_diffs)
(w/'base.sha256').write_text(hashlib.sha256(project.read_bytes()).hexdigest())
print('Cues',len(want),'end',tc(head),'new',round(clock),tc(round(clock)),'playhead',pos0//T,pos//T)
for j in (434,435,436,441,444,454,455,456,477,517,518,521,578,579,599):
 print(j,tc(want[j-1][0]),want[j-1][1]-want[j-1][0],want[j-1][2])
print('removed',len(drop),'moved',len(report),'remaining',len(vid),Counter(r[0] for r in report))
print('first picture after gap:',[(v,a,tc(a),b,n) for v,n,a,b,*z in vid if a in [140073+shift[500],124029+shift[435]]])
print('shifts',shift[435],shift[500],shift[511])
