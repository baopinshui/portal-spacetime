from read_caps import *
from fractions import Fraction
from lxml import etree as X
from zipfile import ZipFile
import uuid,hashlib,shutil
project=scancap.p;full=B/'讲稿.docx'
for f in (source,project,full):shutil.copy2(f,D/('before-'+f.name))
assert len(caps)==len(lines)==468 and [i for i,(a0,b0) in enumerate(zip(caps,lines)) if a0!=b0]==[132,133,134]
assert max(map(width,lines))<=30 and ''.join(caps)==strip_brackets(''.join(p.text for p in d_full.paragraphs))
old=''.join(caps[132:135]);new=''.join(lines[132:135])
with ZipFile(full) as f,ZipFile(D/full.name,'w') as out:
 for e in f.infolist():
  data=f.read(e)
  if e.filename=='word/document.xml':
   assert data.count(old.encode())==1
   data=data.replace(old.encode(),new.encode())
  out.writestr(e,data)
assert [p.text.replace(old,new) for p in d_full.paragraphs]==[p.text for p in Document(D/full.name).paragraphs]
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={el.get('ObjectID'):el for el in root if el.get('ObjectID')};refs=root.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem')
T=4233600000
def dur(t):return Fraction(int(width(t)*2)*150,23)+30
a=sorted(a,key=lambda row:int(row[0]))
refs=sorted(refs,key=lambda ref:int(ids[ref.get('ObjectRef')].findtext('.//Start')))
base=int(a[132][0])//T
phases=[Fraction(k,46) for k in range(-23,23)]
elapsed=Fraction(0)
for j in range(132,len(caps)):
 elapsed+=dur(caps[j]);phases=[q for q in phases if base+int(q+elapsed+Fraction(1,2))==int(a[j][1])//T]
assert phases
acc=phases[0];last=base
for i in range(132,len(lines)):
 item=ids[refs[i].get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')];clip=ids[sub.find('Clip').get('ObjectRef')]
 if lines[i]!=caps[i]:
  fd=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData')
  raw=base64.b64decode(fd.text);orig=caps[i].encode();pos=raw.index(orig);b=lines[i].encode()
  assert raw.count(orig)==1 and int.from_bytes(raw[pos-4:pos],'little')==len(orig) and not any(raw[pos+len(orig):])
  payload=bytearray(raw[:pos-4]+struct.pack('<I',len(b))+b+b'\0');payload.extend(b'\0'*(-len(payload)%4));struct.pack_into('<I',payload,0,len(payload)-12)
  fd.text=base64.b64encode(payload).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(payload).hexdigest()[:24]+f'{len(payload)+12:08x}')))
 acc+=dur(lines[i]);end=base+int(acc+Fraction(1,2))
 item.find('.//Start').text=str(last*T);item.find('.//End').text=str(end*T)
 assert clip.findtext('.//InPoint')=='0';clip.find('.//OutPoint').text=str((end-last)*T);last=end
seq=next(e for e in root.findall('Sequence') if e.findtext('Name')=='传送门')
for e in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 if e.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID') and e.findtext('OriginalDuration')==a[-1][1]:e.find('OriginalDuration').text=str(last*T)
z=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if z.text==a[-1][1]:z.text=str(last*T)
out=D/project.name;out.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
tested=sorted(get(out),key=lambda row:int(row[0]));assert [dec(base64.b64decode(t[2])) for t in tested]==lines and tested[:132]==a[:132]
assert all(x[1]==y[0] and int(x[1])%T==0 for x,y in zip(tested[132:],tested[133:]))
before=X.fromstring(gzip.decompress(project.read_bytes()))
for tag in ['VideoClipTrackItem','AudioClipTrackItem','VideoClipTrack','AudioClipTrack','VideoMediaSource','AudioMediaSource']:
 assert [X.tostring(e) for e in root.findall(tag)]==[X.tostring(e) for e in before.findall(tag)]
print('verified',len(lines),[(int(x[0])//T,int(x[1])//T) for x in tested[132:135]],'final delta',last-int(a[-1][1])//T)
