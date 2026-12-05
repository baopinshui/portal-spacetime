from pathlib import Path
import gzip,os,hashlib,sys
from lxml import etree as X
P=Path('剪辑/传送门.prproj');D=Path('tmp/inertial-linear60')
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
T=4233600000; cut=28331*T;extra=-12*T
orig=get(D/'before.prproj')
expected=[(str(int(a)+(extra if int(a)>=cut else 0)),str(int(b)+(extra if int(a)>=cut else 0)),t) for a,b,t in orig]
if sys.argv[1]=='verify':
 assert get(P)==expected
 print('Verified',len(expected),'cues,',sum(int(a)>=cut for a,b,t in orig),'shifted back by 12 frames');sys.exit()
stage=D/'with-captions.prproj';hashfile=D/'prepared-from.sha256'
if sys.argv[1]=='install':
 assert hashlib.sha256(P.read_bytes()).hexdigest()==hashfile.read_text() and get(stage)==expected
 from shutil import copyfile
 live=P.with_name('传送门.字幕顺延.tmp');copyfile(stage,live);os.replace(live,P);sys.exit()
assert get(P)==orig
data=P.read_bytes();(D/'with-video.prproj').write_bytes(data);r=X.fromstring(gzip.decompress(data))
tr,=r.findall('CaptionDataClipTrack');ids={o.get('ObjectID'):o for o in r if o.get('ObjectID')}
items=[ids[x.get('ObjectRef')] for x in tr.findall('.//TrackItems/TrackItem')]
assert len(items)==len(orig)
for item,(a,b,_),want in zip(items,orig,expected):
 assert (item.findtext('.//Start'),item.findtext('.//End'))==(a,b)
 assert not(int(a)<cut<int(b))
 if int(a)>=cut:
  item.find('.//Start').text,item.find('.//End').text=want[:2]
seq,=[s for s in r.findall('Sequence') if s.findtext('Name')=='传送门']
end,end2=orig[-1][1],expected[-1][1]
for node in r.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 if node.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
  span=node.find('OriginalDuration');assert span.text==end;span.text=end2
zoom=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if zoom is not None and zoom.text==end:zoom.text=end2
stage.write_bytes(gzip.compress(X.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0));assert get(stage)==expected
hashfile.write_text(hashlib.sha256(data).hexdigest())
