from read_caps import *
from fractions import Fraction
from lxml import etree as X
from zipfile import ZipFile
import uuid,hashlib,shutil
project=scancap.p;full=B/'讲稿.docx'
for f in (source,project,full):shutil.copy2(f,D/('before-'+f.name))
assert len(caps)==467 and len(lines)==468 and caps[133]==''.join(lines[133:135])
lines=lines[:133]+[''.join(lines[133:135])]+lines[135:]
assert [i for i,(a0,b0) in enumerate(zip(caps,lines)) if a0!=b0]==[148,149]
assert max(map(width,lines))<=30 and ''.join(caps)==strip_brackets(''.join(p.text for p in d_full.paragraphs))
old=''.join(caps[148:150]);new=''.join(lines[148:150])
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(full) as f,ZipFile(D/full.name,'w') as out:
 for e in f.infolist():
  data=f.read(e)
  if e.filename=='word/document.xml':
   xml=X.fromstring(data)
   found=0
   for para in xml.xpath('.//w:body/w:p',namespaces=ns):
    nodes=para.xpath('./w:r/w:t',namespaces=ns)
    text=''.join(t.text or '' for t in nodes)
    if old not in text:continue
    pivot=text.index(old);found+=1
    index=[(n,k) for n in nodes for k in range(len(n.text or ''))]
    for op,i,j,k,l in reversed(difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
     if op=='equal':continue
     n0,pos=index[pivot+i]
     for n,off in reversed(index[pivot+i:pivot+j]):
      n.text=n.text[:off]+n.text[off+1:]
     n0.text=n0.text[:pos]+new[k:l]+n0.text[pos:]
   assert found==1
   data=X.tostring(xml,encoding='UTF-8',xml_declaration=True,standalone=True)
  out.writestr(e,data)
assert [p.text.replace(old,new) for p in d_full.paragraphs]==[p.text for p in Document(D/full.name).paragraphs]
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={el.get('ObjectID'):el for el in root if el.get('ObjectID')};refs=root.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem')
T=4233600000
def dur(t):return Fraction(int(width(t)*2)*150,23)+30
a=sorted(a,key=lambda row:int(row[0]))
refs=sorted(refs,key=lambda ref:int(ids[ref.get('ObjectRef')].findtext('.//Start')))
base=int(a[148][0])//T
phases=[Fraction(k,46) for k in range(-23,23)]
elapsed=Fraction(0)
for j in range(148,len(caps)):
 elapsed+=dur(caps[j]);phases=[q for q in phases if base+int(q+elapsed+Fraction(1,2))==int(a[j][1])//T]
assert phases
acc=phases[0];last=base
for i in range(148,len(lines)):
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
tested=sorted(get(out),key=lambda row:int(row[0]));assert [dec(base64.b64decode(t[2])) for t in tested]==lines and tested[:148]==a[:148]
assert all(x[1]==y[0] and int(x[1])%T==0 for x,y in zip(tested[148:],tested[149:]))
before=X.fromstring(gzip.decompress(project.read_bytes()))
for tag in ['VideoClipTrackItem','AudioClipTrackItem','VideoClipTrack','AudioClipTrack','VideoMediaSource','AudioMediaSource']:
 assert [X.tostring(e) for e in root.findall(tag)]==[X.tostring(e) for e in before.findall(tag)]
print('verified',len(lines),[(int(x[0])//T,int(x[1])//T) for x in tested[148:150]],'final delta',last-int(a[-1][1])//T)
