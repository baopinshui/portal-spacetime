from pathlib import Path
from PIL import Image
import json,numpy as np,base64,gzip
import xml.etree.ElementTree as E
import sys,time
sys.path.insert(0,'tmp/line-sync-1204')
from examine import T,get,dec,source,full,project,srt,lines,old_doc,strip_brackets
w=Path(__file__).resolve().parent;b=w.parent
before=w/'before-video.prproj';now=project
a=get(before);z=get(now)
o='如果有想观众要深入研究这个时空的性质，';n='如果有观众想要深入研究这个时空的性质，'
assert len(a)==len(z)==490 and all(x[:2]==y[:2] for x,y in zip(a,z))
texts=[dec(base64.b64decode(x[2])) for x in z]
assert texts==[dec(base64.b64decode(x[2])).replace(o,n) for x in a] and texts==lines and ''.join(texts)==strip_brackets(''.join(old_doc)) and texts.count(n)==1
assert [p.splitlines()[2] for p in srt.read_text('utf-8-sig').strip().split('\n\n')]==texts
def edit_ranges(path):
 root=E.fromstring(gzip.decompress(path.read_bytes()));ids={e.get('ObjectID'):e for e in root};uids={e.get('ObjectUID'):e for e in root};out={}
 for seq in root.findall('Sequence'):
  for grp in seq.findall('TrackGroups/TrackGroup/Second'):
   for ref in ids[grp.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
    track=uids[ref.get('ObjectURef')]
    out[seq.findtext('Name'),track.tag,ref.get('Index')]=[(int(item.findtext('.//Start'))//T,int(item.findtext('.//End'))//T) for slot in track.findall('.//ClipItems/TrackItems/TrackItem') for item in [ids[slot.get('ObjectRef')]]]
 return out
prev=edit_ranges(before);final=edit_ranges(now)
for key in prev:
 expected=[(a,74529 if (key==('传送门','VideoClipTrack','0') and (a,b)==(72564,73094)) else b) for a,b in prev[key]]
 assert expected==final[key],key
assert (72564,74529) in final['传送门','VideoClipTrack','0']
audit=json.loads((b/'audit.json').read_text());clock=dict(audit['clock']);rate=audit['physicalSecondsPerFilmSecond']
assert audit['sequenceFrames']==2125 and audit['slowBegin']==644 and audit['slowEnd']==664
assert abs((clock[644]-clock[315])/(644-315)*60-rate)<1e-9
for k in [900,1500,2124]:
 assert abs((clock[k]-clock[664])/(k-664)*60/rate-.085)<1e-9
poses={s['k']:s for s in json.loads((b/'poses.json').read_text())}
assert all(v['mix']==0 and v['brightness'] and v['color'] for v in poses.values())
for k in [643,644,664,900,1500,2124]:
 assert np.allclose(poses[644]['eye'],poses[k]['eye'])
assert np.linalg.norm(np.array(poses[1500]['center'])-poses[2124]['center'])>1
for k in [72564,73047,73048,73068,73159,73850,74528]:
 def image(f):
  with Image.open(f) as x:return np.array(x.convert('RGB').crop((0,0,1920,915)).resize((480,229)),float)
 for _ in range(40):
  try:actual=image(w/f'pr-{k}.png');break
  except OSError:time.sleep(.25)
 else:raise IOError(k)
 err=abs(actual-image(b/'delivery'/f'f{k-72404:04d}.jpg')).mean()
 assert err<4,(k,err)
print('Verified camera, motion, endpoints, sequence cut, other edit timings, and all 490 cues against Word and SRT.')

