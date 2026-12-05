from pathlib import Path
from docx import Document
import json,hashlib,gzip,xml.etree.ElementTree as E,base64,struct,re,shutil,os
B=Path(r'D:\传送门');O=B/'剪辑'/'字幕切分'/'同步_20261124'
lines=json.loads((O/'字幕行.json').read_text(encoding='utf8'));times=json.loads((O/'字幕切分'/'字幕时间表.json').read_text(encoding='utf8'))
original_hashes=json.loads((O/'原文件校验.json').read_text(encoding='utf8'))
for p,h in original_hashes.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,('File changed during preparation',p)
def tree(p):return E.fromstring(gzip.decompress(p.read_bytes()))
r=tree(O/'传送门.prproj');old=tree(B/'剪辑'/'传送门.prproj');ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};uids={x.get('ObjectUID'):x for x in r if x.get('ObjectUID')}
def unresolved(root):
 ii={x.get('ObjectID') for x in root};uu={x.get('ObjectUID') for x in root}
 return sorted((e.tag,a,e.get(a)) for e in root.iter() for a,idx in [('ObjectRef',ii),('ObjectURef',uu)] if e.get(a) and e.get(a) not in idx)
assert unresolved(r)==unresolved(old),('New unresolved references',unresolved(r),unresolved(old))
for tag in ['VideoClipTrack','AudioClipTrack','VideoTrackGroup','AudioTrackGroup','DataTrackGroup']:
 assert [E.tostring(x) for x in r.findall(tag)]==[E.tostring(x) for x in old.findall(tag)],tag
assert E.tostring(r.find('CaptionDataClipTrack').find('CaptionDataTemplateStyle'))==E.tostring(old.find('CaptionDataClipTrack').find('CaptionDataTemplateStyle'))
# Existing non-caption objects must remain byte-identical after XML parsing.
allowed={'CaptionDataClipTrack','CaptionDataClipTrackItem','TranscriptClip','Block','AudioSequenceSource','VideoSequenceSource'}
current={x.get('ObjectID') or x.get('ObjectUID'):x for x in r if x.get('ObjectID') or x.get('ObjectUID')}
for node in old:
 key=node.get('ObjectID') or node.get('ObjectUID')
 if key and node.tag not in allowed and node is not old.find('Sequence'):
  assert E.tostring(node)==E.tostring(current[key]),('Unrelated object changed',node.tag,key)
refs=r.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem');assert len(refs)==len(lines)==len(times)
for ref,line,t in zip(refs,lines,times):
 item=ids[ref.get('ObjectRef')];fd=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData');b=base64.b64decode(fd.text);size=struct.unpack_from('<I',b,400)[0];assert b[404:404+size].decode()==line==t['text']
 assert int(item.findtext('.//Start'))==t['start_frame']*4233600000
 assert int(item.findtext('.//End'))==t['end_frame']*4233600000
 assert not any(c in line for c in '（）()')
for a,b in zip(times,times[1:]):assert a['end_frame']==b['start_frame']
natural=''.join(p.text for p in Document(O/'讲稿.docx').paragraphs)
assert re.sub(r'（[^（）]*）|\([^()]*\)','',natural)==''.join(lines)
screen=Document(B/'讲稿_一行一屏.docx');labels={12:'一，',14:'二，',240:'二，',248:'三，'};actual=[]
for i,p in enumerate(screen.paragraphs):
 s=re.sub(r'（[^（）]*）|\([^()]*\)','',p.text)
 actual.extend(labels.get(i,'')+q for q in s.split('\n') if q.strip())
assert actual==lines
srt=(O/'传送门_字幕.srt').read_text(encoding='utf-8-sig');blocks=srt.strip().split('\n\n');assert len(blocks)==len(lines)
assert [b.split('\n',2)[2] for b in blocks]==lines
files={O/'讲稿.docx':B/'讲稿.docx',O/'传送门.prproj':B/'剪辑'/'传送门.prproj',O/'传送门_字幕.srt':B/'剪辑'/'传送门_字幕.srt',O/'字幕生成说明.txt':B/'剪辑'/'字幕生成说明.txt',O/'字幕切分'/'字幕时间表.json':B/'剪辑'/'字幕切分'/'字幕时间表.json'}
# Check write access before replacing any deliverable.
for dest in files.values():
 if dest.exists():
  with open(dest,'r+b'):pass
backup=O/'原文件备份';backup.mkdir(exist_ok=False)
for dest in files.values():
 if dest.exists():shutil.copy2(dest,backup/dest.name)
completed=[]
try:
 for src,dest in files.items():
  temp=dest.with_name(dest.name+'.sync-tmp');shutil.copy2(src,temp);os.replace(temp,dest);completed.append(dest)
except Exception:
 for dest in completed:shutil.copy2(backup/dest.name,dest)
 raise
for src,dest in files.items():assert src.read_bytes()==dest.read_bytes()
(O/'验证结果.json').write_text(json.dumps(dict(screens=len(lines),fps=60,total_frames=times[-1]['end_frame'],timecode='00:35:23:20',max_width=max(t['width'] for t in times),original_asides_preserved=True,screen_asides_preserved=True,style_preserved=True,no_new_unresolved_references=True,backup=str(backup)),ensure_ascii=False,indent=2),encoding='utf8')
print('PUBLISHED',len(files),'files; backups:',backup)
