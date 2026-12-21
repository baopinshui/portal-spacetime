from pathlib import Path
from fractions import Fraction
from lxml import etree as X
import uuid,hashlib,struct,base64,shutil,copy
D=Path('tmp/time-machine-second-pass')
h=Path('tmp/time-machine-pr-text/read_caps.py').read_text('utf-8-sig')
exec(h[:h.index("s=(B/")])
D=Path('tmp/time-machine-second-pass')
project=scancap.p;srt=B/'剪辑/传送门_字幕.srt'
T=4233600000;rows=sorted(a,key=lambda r:int(r[0]));first=caps.index('甚至，我们还可以利用传送门演示一些经典狭相效应，')
texts=['因为我们跟随方块回到了过去，','我们还可以任意的再次体验这个过程']
base=int(rows[first][0])//T
assert base==55659 and rows[first-1][1]==rows[first][0]
dur=[Fraction(len(t.strip('，'))*300,23)+30 for t in texts]
mid=base+round(dur[0]);shift=round(sum(dur));assert shift==438
lines=caps[:first]+texts+caps[first:]
for f in [project,srt]:shutil.copy2(f,D/('orig-'+f.name))
r=X.fromstring(gzip.decompress(project.read_bytes()))
ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};newid=max(map(int,ids))+1
items=r.find('CaptionDataClipTrack').find('.//TrackItems');refs=list(items)
def related(ref):
 item=ids[ref.get('ObjectRef')]
 sub=ids[item.find('.//SubClip').get('ObjectRef')]
 return [item,ids[item.find('.//Components').get('ObjectRef')],sub,ids[sub.find('Clip').get('ObjectRef')],ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]]
for i in range(first,len(refs)):
 item=related(refs[i])[0];refs[i].set('Index',str(i+2))
 for k in ['Start','End']:
  el=item.find('.//'+k);el.text=str(int(el.text)+shift*T)
for i,t in enumerate(texts):
 group=copy.deepcopy(related(refs[first]));mp={e.get('ObjectID'):str(newid+j) for j,e in enumerate(group)};newid+=len(group)
 for e in group:
  e.set('ObjectID',mp[e.get('ObjectID')]);r.append(e)
  for c in e.iter():
   if c.get('ObjectRef') in mp:c.set('ObjectRef',mp[c.get('ObjectRef')])
   if c.tag=='ClipID':c.text=str(uuid.uuid4())
 item,_,_,clip,block=group
 start,end=[base,mid,base+shift][i:i+2]
 item.find('.//Start').text=str(start*T);item.find('.//End').text=str(end*T)
 assert clip.findtext('.//InPoint')=='0';clip.find('.//OutPoint').text=str((end-start)*T)
 ref=copy.deepcopy(refs[first]);ref.set('ObjectRef',item.get('ObjectID'));ref.set('Index',str(first+i));items.insert(first+i,ref)
 fd=block.find('FormattedTextData');raw=base64.b64decode(fd.text);old=caps[first].encode();b=t.encode()
 pos=raw.index(old);assert not any(raw[pos+len(old):]) and raw.count(old)==1 and int.from_bytes(raw[pos-4:pos],'little')==len(old)
 payload=bytearray(raw[:pos-4]+struct.pack('<I',len(b))+b+b'\0');payload.extend(b'\0'*(-len(payload)%4));struct.pack_into('<I',payload,0,len(payload)-12)
 fd.text=base64.b64encode(payload).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(payload).hexdigest()[:24]+f'{len(payload)+12:08x}')))
seq=next(e for e in r.findall('Sequence') if e.findtext('Name')=='传送门')
for e in r.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 if e.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID') and e.findtext('OriginalDuration')==rows[-1][1]:e.find('OriginalDuration').text=str(int(rows[-1][1])+shift*T)
z=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if z is not None and z.text==rows[-1][1]:z.text=str(int(z.text)+shift*T)
out=D/project.name;out.write_bytes(gzip.compress(X.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0))
tested=get(out);assert [dec(base64.b64decode(v[2])) for v in tested]==lines
assert tested[:first]==rows[:first] and all((int(x[0])+shift*T,int(x[1])+shift*T,x[2])==(int(y[0]),int(y[1]),y[2]) for x,y in zip(rows[first:],tested[first+2:]))
def stamp(t):
 ms=(int(t)//T*1000+30)//60
 return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(D/srt.name).write_bytes(('\r\n\r\n'.join(f'{i+1}\r\n{stamp(row[0])} --> {stamp(row[1])}\r\n{t}' for i,(row,t) in enumerate(zip(tested,lines)))+'\r\n').encode('utf-8-sig'))
print(base,mid,base+shift,shift,'frames',len(lines),'captions')
