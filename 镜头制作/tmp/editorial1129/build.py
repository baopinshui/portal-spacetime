from read_caps import *
from fractions import Fraction
from lxml import etree as X
import uuid,hashlib,shutil
project=scancap.p;full=B/'讲稿.docx'
assert source.read_bytes()==(D/'source.docx').read_bytes() and full.read_bytes()==(D/'before.docx').read_bytes()
assert ''.join(caps)==strip_brackets(''.join(p.text for p in d_full.paragraphs))
assert lines[:97]==caps[:97] and lines[98]==caps[100] and lines[101:]==caps[102:] and max(map(width,lines))<=30
for old,new in [(''.join(caps[97:100]),lines[97]),(caps[101],''.join(lines[99:101]))]:
 hits=[r for p in d_full.paragraphs for r in p.runs if old in r.text];assert len(hits)==1
 hits[0].text=hits[0].text.replace(old,new)
d_full.save(D/full.name)
assert strip_brackets(''.join(p.text for p in Document(D/full.name).paragraphs))==''.join(lines)
shutil.copy2(project,D/'with-media.prproj')
root=X.fromstring(gzip.decompress(project.read_bytes()));ids={n.get('ObjectID'):n for n in root if n.get('ObjectID')}
items=root.find('CaptionDataClipTrack').find('.//TrackItems');refs=list(items);T=4233600000
def nodes(ref):
 item=ids[ref.get('ObjectRef')];block=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')]
 return item,block,ids[sub.find('Clip').get('ObjectRef')]
order=list(range(97))+[99,100,101,98]+list(range(102,len(refs)))
assert len(order)==len(lines) and len(set(order))==len(lines)
for ref in refs:items.remove(ref)
for index in order:items.append(refs[index])
# Drop objects owned by the removed cue. ProjectViewState has its own nested ID space.
unused=refs[97];item,block,clip=nodes(unused)
sub=ids[item.find('.//SubClip').get('ObjectRef')];chain=ids[item.find('.//Components').get('ObjectRef')]
for el in [item,sub,clip,block,chain]:
 real=[n for n in root.xpath('//*[@ObjectRef=$id]',id=el.get('ObjectID')) if not n.xpath('ancestor::ProjectViewState.List')]
 assert not real,[(n.tag,n.attrib) for n in real]
 root.remove(el)
phase=Fraction(21,46);dur=lambda t:Fraction(int(width(t)*2)*150,23)+30
def rounded(q):return int(q+Fraction(1,2))
base=int(a[97][0])//T;s=phase
for j in range(97,len(caps)):
 s+=dur(caps[j]);assert base+rounded(s)==int(a[j][1])//T
acc=phase;last=base
for i in range(97,len(lines)):
 ref=refs[order[i]];ref.set('Index',str(i));item,block,clip=nodes(ref);fd=block.find('FormattedTextData')
 raw=base64.b64decode(fd.text);old=dec(raw)
 if old!=lines[i]:
  orig=old.encode();pos=raw.index(orig);new=lines[i].encode()
  assert raw.count(orig)==1 and int.from_bytes(raw[pos-4:pos],'little')==len(orig) and not any(raw[pos+len(orig):])
  payload=bytearray(raw[:pos-4]+struct.pack('<I',len(new))+new+b'\0');payload.extend(b'\0'*(-len(payload)%4));struct.pack_into('<I',payload,0,len(payload)-12)
  fd.text=base64.b64encode(payload).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(payload).hexdigest()[:24]+f'{len(payload)+12:08x}')))
 acc+=dur(lines[i]);end=base+rounded(acc)
 item.find('.//Start').text=str(last*T);item.find('.//End').text=str(end*T)
 assert clip.findtext('.//InPoint')=='0';clip.find('.//OutPoint').text=str((end-last)*T);last=end
seq=next(s for s in root.findall('Sequence') if s.findtext('Name')=='传送门')
for e in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 if e.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID') and e.findtext('OriginalDuration')==a[-1][1]: e.find('OriginalDuration').text=str(last*T)
z=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if z.text==a[-1][1]:z.text=str(last*T)
out=D/project.name;out.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
tested=get(out);assert [dec(base64.b64decode(v[2])) for v in tested]==lines and tested[:97]==a[:97]
assert all(t[1]==u[0] and int(t[1])%T==0 for t,u in zip(tested[97:],tested[98:]))
before=X.fromstring(gzip.decompress(project.read_bytes()))
for tag in ['VideoClipTrackItem','AudioClipTrackItem','VideoClipTrack','AudioClipTrack','VideoMediaSource','AudioMediaSource']:
 assert [X.tostring(el) for el in root.findall(tag)]==[X.tostring(el) for el in before.findall(tag)]
(D/'times.txt').write_text('\n'.join(f'{int(t[0])//T//3600:02}:{int(t[0])//T//60%60:02}  {l}' for t,l in zip(tested,lines)),encoding='utf8')
print('verified',len(lines),last,'frames, changed total',last-int(a[-1][1])//T)
