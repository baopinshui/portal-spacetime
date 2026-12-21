from pathlib import Path
from docx import Document
from fractions import Fraction
import gzip,xml.etree.ElementTree as E,base64,struct,copy,uuid,json,unicodedata,hashlib
O=Path(r'D:\传送门\剪辑');P=Path(r'D:\类空观者\视频，音频，剪辑\类空观者_人声统一_v2音色修正.prproj');T=254016000000;FPS=60;FRAME=T//FPS
source_hash=hashlib.sha256(P.read_bytes()).hexdigest();r=E.fromstring(gzip.decompress(P.read_bytes()))
ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};uids={x.get('ObjectUID'):x for x in r if x.get('ObjectUID')}
lines=[]
for p in Document(r'D:\传送门\讲稿_一行一屏.docx').paragraphs:
 t=p.text
 if p._p.xpath('./w:pPr/w:numPr'):t='一，'+t
 lines.extend(s for s in t.split('\n') if s.strip())
def width2(s):return sum(1 if c.isascii() and c.isalpha() else 2 for c in s if unicodedata.category(c)[0] not in 'PZC')
assert len(lines)==180 and all(width2(s)<=60 for s in lines)
# Round cumulative boundaries to nearest frame so individual errors do not accumulate.
boundary=Fraction(0);endframe=0;timing=[]
for i,s in enumerate(lines):
 duration=Fraction(width2(s)*5,46)+Fraction(1,2);boundary+=duration
 n=(boundary*FPS+Fraction(1,2)).numerator//(boundary*FPS+Fraction(1,2)).denominator
 timing.append(dict(screen=i+1,text=s,width=width2(s)/2,start_frame=endframe,end_frame=n,ideal_seconds=float(duration),duration_seconds=(n-endframe)/FPS));endframe=n
# Remove timeline media, transitions, previews and links. Keep empty tracks and original settings.
for track in r.findall('VideoClipTrack')+r.findall('AudioClipTrack'):
 for parent in track.findall('.//TrackItems')+track.findall('.//TransitionItems'):
  for child in list(parent):
   if child.get('ObjectRef') or child.get('ObjectURef') or child.tag in ('TrackItem','TrackItems','TransitionItem','TransitionItems'):parent.remove(child)
seq=r.find('Sequence');seq.find('Name').text='传送门';seq.find('PersistentGroupContainer').clear()
props=seq.find('./Node/Properties')
for child in list(props):
 if 'Export' in child.tag or child.tag.startswith('HSL.'):props.remove(child)
for tag,value in [('MZ.EditLine','0'),('MZ.WorkOutPoint',str(endframe*FRAME)),('Monitor.ProgramZoomOut',str(endframe*FRAME)),('TL.SQVisibleBaseTime','0'),('TL.SQTimePerPixel','0.9')]:
 x=props.find(tag)
 if x is not None:x.text=value
for tag in ['AudioSequenceSource','VideoSequenceSource']:r.find(tag).find('OriginalDuration').text=str(endframe*FRAME)
# New root bin contains only the new sequence and the copied caption style.
rootbin=r.find('RootProjectItem');items=rootbin.find('./ProjectItemContainer/Items');items.clear();items.set('Version','1')
for i,uid in enumerate(['f98cd23b-687b-42f6-808b-8e4b1deb0f60','3556d8b2-d75c-4544-bd32-0ff0e04b597c']):E.SubElement(items,'Item',Index=str(i),ObjectURef=uid)
rootbin.find('./ProjectItem/Node/Properties').clear()
uids['f98cd23b-687b-42f6-808b-8e4b1deb0f60'].find('./ProjectItem/Name').text='传送门'
uids['0f101677-7e06-432f-bc5e-cd09757c3485'].find('Name').text='传送门'
ids['1'].find('./Node/Properties').clear()
# Old source TTS track was muted through its fader. New empty tracks must be usable.
for x in r.findall('AudioComponentParam'):
 if x.findtext('Name')=='静音':
  v=x.find('CurrentValue');k=x.find('StartKeyframe')
  if v is not None:v.text='false'
  if k is not None:k.text=k.text.replace('true','false')
# Copy the actual final timeline caption block, not the earlier imported SRT style.
track=r.find('CaptionDataClipTrack');trackitems=track.find('.//TrackItems');trackitems.clear();trackitems.set('Version','1')
template_ids=['1777','2404','2405','3235','2406'];nextid=max(map(int,ids))+1
raw=base64.b64decode(ids['2406'].findtext('FormattedTextData'));assert len(raw)==492 and struct.unpack_from('<I',raw,400)[0]==86
style_prefix=raw[4:400]
def encode(s):
 text=s.encode('utf8');b=bytearray(raw[:400]+struct.pack('<I',len(text))+text+b'\0');b.extend(b'\0'*((-len(b))%4));struct.pack_into('<I',b,0,len(b)-12);return bytes(b)
for c in timing:
 remap={old:str(nextid+i) for i,old in enumerate(template_ids)};nextid+=len(template_ids)
 nodes={old:copy.deepcopy(ids[old]) for old in template_ids}
 for old,node in nodes.items():
  node.set('ObjectID',remap[old])
  for e in node.iter():
   if e.get('ObjectRef') in remap:e.set('ObjectRef',remap[e.get('ObjectRef')])
   if e.tag in ('ClipID','ID') and e.text and len(e.text)==36:e.text=str(uuid.uuid4())
  r.append(node)
 item=nodes['1777'];item.find('.//Start').text=str(c['start_frame']*FRAME);item.find('.//End').text=str(c['end_frame']*FRAME)
 clip=nodes['3235'];clip.find('.//InPoint').text='0';clip.find('.//OutPoint').text=str((c['end_frame']-c['start_frame'])*FRAME)
 block=nodes['2406'].find('FormattedTextData');block.text=base64.b64encode(encode(c['text'])).decode();block.set('BinaryHash',str(uuid.UUID(hashlib.md5(encode(c['text'])).hexdigest()[:24]+f'{len(encode(c["text"]))+12:08x}')))
 E.SubElement(trackitems,'TrackItem',Index=str(c['screen']-1),ObjectRef=remap['1777'])
# Keep only the object graph reachable from the new project; removes unrelated old assets.
ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};uids={x.get('ObjectUID'):x for x in r if x.get('ObjectUID')}
keep=set();stack=[ids['1']]
while stack:
 x=stack.pop()
 if id(x) in keep:continue
 keep.add(id(x))
 for e in x.iter():
  for attr,lookup in [('ObjectRef',ids),('ObjectURef',uids)]:
   key=e.get(attr)
   if key in lookup:stack.append(lookup[key])
for x in list(r):
 if (x.get('ObjectID') or x.get('ObjectUID')) and id(x) not in keep:r.remove(x)
# Give this project independent object identities, consistently across all references.
uidmap={x.get('ObjectUID'):str(uuid.uuid4()) for x in r if x.get('ObjectUID')}
for x in r.iter():
 for a in ('ObjectUID','ObjectURef'):
  if x.get(a) in uidmap:x.set(a,uidmap[x.get(a)])
# Persist project and companion captions.
project=O/'传送门.prproj';# Regenerate the project created by this script for the requested 60 fps.
for e in r.iter():
 if e.tag=='FrameRate' and e.text=='10160640000':e.text=str(FRAME)
project.write_bytes(gzip.compress(E.tostring(r,encoding='utf-8',xml_declaration=True)))
def timestamp(frame):
 ms=round(frame*1000/FPS);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{s:02},{ms:03}'
(O/'传送门_字幕.srt').write_text('\n\n'.join(f"{c['screen']}\n{timestamp(c['start_frame'])} --> {timestamp(c['end_frame'])}\n{c['text']}" for c in timing)+'\n',encoding='utf-8-sig')
(O/'字幕切分'/'字幕时间表.json').write_text(json.dumps(timing,ensure_ascii=False,indent=2),encoding='utf8')
# Round-trip validation: all references resolve, no external media, exact style/text, no gaps.
check=E.fromstring(gzip.decompress(project.read_bytes()));ci={x.get('ObjectID'):x for x in check if x.get('ObjectID')};cu={x.get('ObjectUID'):x for x in check if x.get('ObjectUID')}
for x in check.iter():
 for a,lookup in [('ObjectRef',ci),('ObjectURef',cu)]:
  if x.get(a):assert x.get(a) in lookup,(x.tag,a,x.get(a))
refs=check.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem');assert len(refs)==len(lines)
for i,ref in enumerate(refs):
 item=ci[ref.get('ObjectRef')];b=base64.b64decode(ci[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].findtext('FormattedTextData'));n=struct.unpack_from('<I',b,400)[0]
 assert b[404:404+n].decode()==lines[i] and b[4:400]==style_prefix
 assert int(item.findtext('.//Start'))==timing[i]['start_frame']*FRAME
 assert int(item.findtext('.//End'))==timing[i]['end_frame']*FRAME
 if i:assert timing[i]['start_frame']==timing[i-1]['end_frame']
for media in check.findall('Media'):assert media.findtext('Infinite')=='true'
assert hashlib.sha256(P.read_bytes()).hexdigest()==source_hash
print(json.dumps(dict(project=str(project),captions=len(lines),fps=FPS,duration=endframe/FPS,timecode=timestamp(endframe),objects=len(check),external_media=0,font='MiSansVF-Demibold',max_duration_error=max(abs(c['duration_seconds']-c['ideal_seconds']) for c in timing)),ensure_ascii=False))
