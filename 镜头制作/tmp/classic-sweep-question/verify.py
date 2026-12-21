from pathlib import Path
import time,gzip,numpy as np
from lxml import etree as E
from PIL import Image
d=Path(__file__).resolve().parent
def track_info(p):
 r=E.fromstring(gzip.decompress(p.read_bytes()));ids={x.get('ObjectID'):x for x in r};uids={x.get('ObjectUID'):x for x in r};out={}
 for s in r.findall('Sequence'):
  for g in s.findall('TrackGroups/TrackGroup/Second'):
   for t in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
    tr=uids[t.get('ObjectURef')]
    for b in ('ClipItems','TransitionItems'):
     group=[]
     for it in tr.findall('.//'+b+'/TrackItems/TrackItem'):
      x=ids[it.get('ObjectRef')];ti=x.find('.//TrackItem');block=x.find('.//BlockVectorItem');sub=x.find('.//SubClip')
      clip=None if sub is None else ids[ids[sub.get('ObjectRef')].find('Clip').get('ObjectRef')]
      group.append((ti.findtext('Start'),ti.findtext('End'),None if clip is None else clip.findtext('.//InPoint'),None if clip is None else clip.findtext('.//OutPoint'),None if block is None else ids[block.get('ObjectRef')].findtext('FormattedTextData')))
     out[s.findtext('Name'),tr.tag,t.get('Index'),b]=group
 return out
before=track_info(d/'before.prproj'); after=track_info(Path('剪辑/传送门.prproj'))
T=4233600000
for a,b in [(59011,59360),(59360,59651)]:
 before['传送门','VideoClipTrack','0','ClipItems'].append((str(a*T),str(b*T),'0',str((b-a)*T),None))
assert before==after,'Timeline contents changed outside the inserted video'
print('All track items, transitions and caption payloads match the original plus both new clips.')
for n in (0,103,167,290,348,349,434,460,496,566,639):
 p=d/f'pr-{n}.png'
 for i in range(40):
  try: image=Image.open(p).convert('RGB');break
  except OSError:time.sleep(.25)
 else:raise IOError(p)
 def small(a):return np.asarray(a.resize((480,270),Image.Resampling.LANCZOS),dtype=np.float32)[:227]
 mae=np.abs(small(image)-small(Image.open(d/'delivery'/f'f{n:04d}.jpg'))).mean()
 print('Premiere',n,'mean RGB deviation',round(float(mae),2))
 assert mae<5

