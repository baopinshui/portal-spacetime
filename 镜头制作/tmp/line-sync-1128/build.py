from read_caps import *
from fractions import Fraction
from lxml import etree as X
import shutil,copy,uuid,hashlib
project=scancap.p;full=B/'讲稿.docx'
for f in (source,project,full):shutil.copy2(f,D/('before-'+f.name))
assert ''.join(caps)==strip_brackets(''.join(p.text for p in d_full.paragraphs))
assert caps[:401]==lines[:401] and caps[405:]==lines[412:] and max(map(width,lines))<=30
oldtext=''.join(caps[401:405]);newtext=''.join(lines[401:412])
p,=[p for p in d_full.paragraphs if oldtext in p.text]
start=p.text.index(oldtext)
runs=p.runs
bounds=[];at=0
for run in runs:
 bounds.append((at,at+len(run.text)));at+=len(run.text)
for tag,i,j,k,l in reversed(difflib.SequenceMatcher(None,oldtext,newtext,autojunk=False).get_opcodes()):
 if tag=='equal':continue
 lo=start+i; hi=start+j
 ri=next(n for n,(a0,b0) in enumerate(bounds) if a0<=lo<b0)
 for n in reversed(range(ri,len(runs))):
  a0,b0=bounds[n]
  if n!=ri and a0>=hi:continue
  left=max(0,lo-a0);right=min(b0-a0,hi-a0)
  runs[n].text=runs[n].text[:left]+(newtext[k:l] if n==ri else '')+runs[n].text[right:]
d_full.save(D/full.name)
assert [p.text for p in Document(D/full.name).paragraphs]==[p.text.replace(oldtext,newtext) for p in Document(full).paragraphs]
r=X.fromstring(gzip.decompress(project.read_bytes()))
ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};tr,=r.findall('CaptionDataClipTrack');items=tr.find('.//TrackItems');refs=items.findall('TrackItem');T=4233600000
def nodes(ref):
 item=ids[ref.get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')]
 return [item,ids[item.find('.//Components').get('ObjectRef')],sub,ids[sub.find('Clip').get('ObjectRef')],ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]]
newid=max(map(int,ids))+1
# Seven extra caption clips share the track's existing transcript source and style.
for _ in range(7):
 group=copy.deepcopy(nodes(refs[401]));mapping={el.get('ObjectID'):str(newid+i) for i,el in enumerate(group)};newid+=len(group)
 for el in group:
  el.set('ObjectID',mapping[el.get('ObjectID')]);ids[el.get('ObjectID')]=el;r.append(el)
  for sub in el.iter():
   key=sub.get('ObjectRef')
   if key in mapping:sub.set('ObjectRef',mapping[key])
   if sub.tag=='ClipID':sub.text=str(uuid.uuid4())
 ref=copy.deepcopy(refs[401]);ref.set('ObjectRef',group[0].get('ObjectID'));items.insert(items.index(refs[402]),ref)
def duration(t):return Fraction(int(width(t)*2)*150,23)+30
base=int(a[401][0])//T
# Recover the rounding phase from unaffected caption boundaries near the edit.
phases=[Fraction(i,46) for i in range(-23,23)]
s=Fraction(0)
for j in range(401,len(a)):
 s+=duration(caps[j]);phases=[v for v in phases if base+int(s+v+Fraction(1,2))==int(a[j][1])//T]
for j in range(400,-1,-1):
 cum=sum(map(duration,caps[j:401]),Fraction());opts=[v for v in phases if base+((v-cum+Fraction(1,2))//1)==int(a[j][0])//T]
 if not opts:break
 phases=opts
phase=phases[len(phases)//2];last=base;acc=phase
for i,ref in enumerate(items.findall('TrackItem')):
 if i<401:continue
 ref.set('Index',str(i));item,_,_,clip,block=nodes(ref)
 fd=block.find('FormattedTextData');raw=base64.b64decode(fd.text);old=dec(raw)
 if old!=lines[i]:
  orig=old.encode();pos=raw.index(orig);b=lines[i].encode()
  assert raw.count(orig)==1 and int.from_bytes(raw[pos-4:pos],'little')==len(orig) and not any(raw[pos+len(orig):])
  payload=bytearray(raw[:pos-4]+struct.pack('<I',len(b))+b+b'\0');payload.extend(b'\0'*(-len(payload)%4));struct.pack_into('<I',payload,0,len(payload)-12)
  fd.text=base64.b64encode(payload).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(payload).hexdigest()[:24]+f'{len(payload)+12:08x}')))
 acc+=duration(lines[i]);end=base+int(acc+Fraction(1,2))
 item.find('.//Start').text=str(last*T);item.find('.//End').text=str(end*T)
 assert clip.findtext('.//InPoint')=='0';clip.find('.//OutPoint').text=str((end-last)*T);last=end
seq=next(s for s in r.findall('Sequence') if s.findtext('Name')=='传送门')
for node in r.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 if node.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
  el=node.find('OriginalDuration');el.text=str(max(int(el.text),last*T))
zoom=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if zoom.text==a[-1][1]:zoom.text=str(last*T)
out=D/project.name;out.write_bytes(gzip.compress(X.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0))
tested=get(out);assert len(tested)==len(lines)
assert [dec(base64.b64decode(t[2])) for t in tested]==lines
assert tested[:401]==a[:401]
assert all(t[1]==u[0] and int(t[1])%T==0 for t,u in zip(tested[401:],tested[402:]))
before=X.fromstring(gzip.decompress(project.read_bytes()))
for tag in ['VideoClipTrackItem','AudioClipTrackItem','VideoClipTrack','AudioClipTrack','VideoMediaSource','AudioMediaSource']:
 assert [X.tostring(el) for el in r.findall(tag)]==[X.tostring(el) for el in before.findall(tag)]
assert strip_brackets(''.join(p.text for p in Document(D/full.name).paragraphs))==''.join(lines)
print('verified',len(tested),'start',base,'end',last,'added frames',last-int(a[-1][1])//T,'phase',phase)
