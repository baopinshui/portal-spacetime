from pathlib import Path
from docx import Document
from fractions import Fraction
import gzip,xml.etree.ElementTree as E,base64,struct,copy,uuid,json,unicodedata,hashlib,shutil,datetime
O=Path('D:\\传送门\\剪辑\\字幕切分\\同步_20261124'); project=O/'传送门.prproj'; r=E.fromstring(gzip.decompress(project.read_bytes())); ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')}; FRAME=4233600000
lines=json.loads((O/'字幕行.json').read_text(encoding='utf8'))
def width2(s):return sum(1 if c.isascii() and c.isalpha() else 2 for c in s if unicodedata.category(c)[0] not in 'PZC')
assert all(width2(s)<=60 for s in lines)
boundary=Fraction(0);endframe=0;timing=[]
for i,s in enumerate(lines):
 duration=Fraction(width2(s)*5,46)+Fraction(1,2);boundary+=duration;n=int(boundary*60+Fraction(1,2))
 timing.append(dict(screen=i+1,text=s,width=width2(s)/2,start_frame=endframe,end_frame=n,ideal_seconds=float(duration),duration_seconds=(n-endframe)/60));endframe=n
track=r.find('CaptionDataClipTrack');items=track.find('.//TrackItems');oldrefs=list(items)
def graph(ref):
 item=ids[ref.get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')]
 return [item,ids[item.find('.//Components').get('ObjectRef')],sub,ids[sub.find('Clip').get('ObjectRef')],ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]]
template=graph(oldrefs[0]);raw=base64.b64decode(template[-1].findtext('FormattedTextData'));assert struct.unpack_from('<I',raw,400)[0]<len(raw)-404
unchanged={id(x):E.tostring(x) for x in r if x.tag in ['VideoClipTrack','AudioClipTrack','VideoTrackGroup','AudioTrackGroup','DataTrackGroup']}
style=E.tostring(track.find('CaptionDataTemplateStyle'));nextid=max(map(int,ids))+1
for c in timing:
 i=c['screen']-1
 if i<len(oldrefs): nodes=graph(oldrefs[i])
 else:
  nodes=[copy.deepcopy(x) for x in template];remap={x.get('ObjectID'):str(nextid+j) for j,x in enumerate(nodes)};nextid+=len(nodes)
  for node in nodes:
   node.set('ObjectID',remap[node.get('ObjectID')])
   for e in node.iter():
    if e.get('ObjectRef') in remap:e.set('ObjectRef',remap[e.get('ObjectRef')])
    if e.tag in ('ClipID','ID') and e.text and len(e.text)==36:e.text=str(uuid.uuid4())
   r.append(node)
  E.SubElement(items,'TrackItem',Index=str(i),ObjectRef=nodes[0].get('ObjectID'))
 item,chain,sub,clip,block=nodes
 item.find('.//Start').text=str(c['start_frame']*FRAME);item.find('.//End').text=str(c['end_frame']*FRAME)
 clip.find('.//InPoint').text='0';clip.find('.//OutPoint').text=str((c['end_frame']-c['start_frame'])*FRAME)
 text=c['text'].encode();b=bytearray(raw[:400]+struct.pack('<I',len(text))+text+b'\0');b.extend(b'\0'*((-len(b))%4));struct.pack_into('<I',b,0,len(b)-12)
 f=block.find('FormattedTextData');f.text=base64.b64encode(b).decode();f.set('BinaryHash',str(uuid.UUID(hashlib.md5(b).hexdigest()[:24]+f'{len(b)+12:08x}')))
for ref in oldrefs[len(lines):]:items.remove(ref)
for tag in ['AudioSequenceSource','VideoSequenceSource']:
 for source in r.findall(tag):
  if source.find('.//Sequence').get('ObjectURef')==r.find('Sequence').get('ObjectUID'):
   source.find('OriginalDuration').text=str(max(int(source.findtext('OriginalDuration')),endframe*FRAME))
for tag in ['MZ.WorkOutPoint','Monitor.ProgramZoomOut']:
 e=r.find('Sequence').find('./Node/Properties/'+tag)
 if e is not None:e.text=str(endframe*FRAME)
assert E.tostring(track.find('CaptionDataTemplateStyle'))==style
for x in r:
 if id(x) in unchanged:assert E.tostring(x)==unchanged[id(x)]
backup=O/'字幕切分'/('同步前备份_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir()
for p in [project,O/'传送门_字幕.srt',O/'字幕生成说明.txt',O/'字幕切分'/'字幕时间表.json']:
 if p.exists():shutil.copy2(p,backup/p.name)
project.write_bytes(gzip.compress(E.tostring(r,encoding='utf-8',xml_declaration=True)))
def timestamp(f):
 ms=round(f*1000/60);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{s:02},{ms:03}'
(O/'传送门_字幕.srt').write_text('\n\n'.join(f"{c['screen']}\n{timestamp(c['start_frame'])} --> {timestamp(c['end_frame'])}\n{c['text']}" for c in timing)+'\n',encoding='utf-8-sig')
(O/'字幕切分'/'字幕时间表.json').write_text(json.dumps(timing,ensure_ascii=False,indent=2),encoding='utf8')
h,rem=divmod(endframe,216000);m,rem=divmod(rem,3600);s,f=divmod(rem,60);tc=f'{h:02}:{m:02}:{s:02}:{f:02}'
p=O/'字幕生成说明.txt';note=p.read_text(encoding='utf8');import re
note=re.sub(r'字幕：\d+屏',f'字幕：{len(lines)}屏',note);note=re.sub(r'总时长：[^（]+',f'总时长：{tc}',note);p.write_text(note,encoding='utf8')
r=E.fromstring(gzip.decompress(project.read_bytes()));ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};refs=r.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem');assert len(refs)==len(lines)
for ref,c in zip(refs,timing):
 item=ids[ref.get('ObjectRef')];block=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')];b=base64.b64decode(block.findtext('FormattedTextData'));n=struct.unpack_from('<I',b,400)[0]
 assert b[404:404+n].decode()==c['text'] and b[4:400]==raw[4:400]
 assert int(item.findtext('.//Start'))==c['start_frame']*FRAME and int(item.findtext('.//End'))==c['end_frame']*FRAME
for a,b in zip(timing,timing[1:]):assert a['end_frame']==b['start_frame']
assert r.find('VideoTrackGroup').findtext('.//FrameRate')==str(FRAME)
print(json.dumps(dict(screens=len(lines),max_width=max(map(width2,lines))/2,timecode=tc,fps=60,backup=str(backup)),ensure_ascii=False))
