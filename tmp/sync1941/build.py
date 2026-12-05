from pathlib import Path
import json,gzip,struct,base64,copy,uuid,re,shutil,unicodedata,hashlib
from fractions import Fraction
from lxml import etree as E
from docx import Document
B=Path.cwd();D=B/'tmp/sync1941';project=B/'剪辑/传送门.prproj';full=B/'讲稿.docx'
for p in [project,full]:shutil.copy2(p,D/('before-'+p.name))
lines=json.loads((D/'lines.json').read_text(encoding='utf8'));old=lines[:9]+lines[11:];d=Document(full);p,=[p for p in d.paragraphs if old[8]+old[9] in p.text];run,=[r for r in p.runs if old[8]+old[9] in r.text];run.text=run.text.replace(old[8],old[8]+''.join(lines[9:11]));d.save(D/full.name)
assert re.sub(r'（[^（）]*）|\([^()]*\)','', ''.join(p.text for p in Document(D/full.name).paragraphs))==''.join(lines)
r=E.fromstring(gzip.decompress(project.read_bytes()));ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};tr,=r.findall('CaptionDataClipTrack');container=tr.find('.//TrackItems');refs=container.findall('TrackItem');assert len(refs)==len(old)
T=4233600000
def nodes(ref):
 x=ids[ref.get('ObjectRef')];sub=ids[x.find('.//SubClip').get('ObjectRef')];return [x,ids[x.find('.//Components').get('ObjectRef')],sub,ids[sub.find('Clip').get('ObjectRef')],ids[x.find('BlockVector/BlockVectorItem').get('ObjectRef')]]
def ticks(x,k):return int(x.findtext('.//'+k))
def duration(t):
 w=sum(1 if c.isascii() and c.isalpha() else 2 for c in t if unicodedata.category(c)[0] not in 'PZC')
 assert w<=60
 return (Fraction(w*5,46)+Fraction(1,2))*60
def rounded(v):return int(v+Fraction(1,2))
base=sum(map(duration,old[:9]));cut=ticks(nodes(refs[9])[0],'Start');assert cut==ticks(nodes(refs[8])[0],'End');bounds=[cut]+[cut+T*(rounded(base+sum(map(duration,lines[9:k])))-rounded(base)) for k in (10,11)]
delta=bounds[-1]-cut;oldend=ticks(nodes(refs[-1])[0],'End')
for i,ref in enumerate(refs):
 x,_,_,_,bl=nodes(ref);raw=base64.b64decode(bl.findtext('FormattedTextData'));assert old[i].encode() in raw
 if i>=9:
  for k in ('Start','End'):x.find('.//'+k).text=str(ticks(x,k)+delta)
newid=max(map(int,ids))+1
for k in range(2):
 group=copy.deepcopy(nodes(refs[9]));mapping={e.get('ObjectID'):str(newid+j) for j,e in enumerate(group)};newid+=len(group)
 for e in group:
  e.set('ObjectID',mapping[e.get('ObjectID')]);r.append(e)
  for sub in e.iter():
   if sub.get('ObjectRef') in mapping:sub.set('ObjectRef',mapping[sub.get('ObjectRef')])
   if sub.tag in ('ClipID','ID') and len(sub.text or '')==36:sub.text=str(uuid.uuid4())
 x,_,_,clip,bl=group
 for key,t in zip(('Start','End'),bounds[k:k+2]):x.find('.//'+key).text=str(t)
 clip.find('.//OutPoint').text=str(bounds[k+1]-bounds[k]);fd=bl.find('FormattedTextData');raw=base64.b64decode(fd.text)
 pos=raw.index(old[9].encode());assert struct.unpack_from('<I',raw,pos-4)[0]==len(old[9].encode())
 text=lines[9+k].encode();b=bytearray(raw[:pos-4]+struct.pack('<I',len(text))+text+b'\0');b.extend(b'\0'*(-len(b)%4));struct.pack_into('<I',b,0,len(b)-12)
 fd.text=base64.b64encode(b).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(b).hexdigest()[:24]+f'{len(b)+12:08x}')))
 ref=copy.deepcopy(refs[9]);ref.set('ObjectRef',x.get('ObjectID'));container.insert(container.index(refs[9]),ref)
for i,e in enumerate(container.findall('TrackItem')):e.set('Index',str(i))
seq=next(a for a in r.findall('Sequence') if a.findtext('Name')=='传送门')
for tag in ['AudioSequenceSource','VideoSequenceSource']:
 for x in r.findall(tag):
  ref=x.find('.//Sequence')
  if ref is not None and ref.get('ObjectURef')==seq.get('ObjectUID'):
   el=x.find('OriginalDuration')
   if el is not None:el.text=str(max(int(el.text),oldend+delta))
for tag in ['MZ.WorkOutPoint','Monitor.ProgramZoomOut']:
 el=seq.find('./Node/Properties/'+tag)
 if el is not None and el.text==str(oldend):el.text=str(oldend+delta)
(D/project.name).write_bytes(gzip.compress(E.tostring(r,encoding='UTF-8',xml_declaration=True)))
print('times', [v//T for v in bounds], 'delta', delta//T)
