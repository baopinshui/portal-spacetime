from pathlib import Path
from lxml import etree as E
import gzip,sys
import xml.etree.ElementTree as ET
sys.path.insert(0,'tmp/caption-font');import scancap
D=Path('tmp/spacelike-default-rendezvous');old=D/'before.prproj';new=Path('剪辑/传送门.prproj')
def read(p):
 b=gzip.decompress(p.read_bytes());r=E.fromstring(b);ids={n.get('ObjectID'):n for n in r if n.get('ObjectID')}
 def rows(tag):
  ret=[]
  for n in r.findall(tag):
   sub=ids[n.find('.//SubClip').get('ObjectRef')];ret.append((sub.findtext('Name'),tuple(n.findtext('.//'+k) for k in ['Start','End']),sub.find('MasterClip').get('ObjectURef')))
  return set(ret)
 return rows('VideoClipTrackItem'),rows('AudioClipTrackItem'),scancap.get(ET.fromstring(b))[0]
v0,a0,c0=read(old);v,a,c=read(new)
assert a0==a and [x.text for x in c0]==[x.text for x in c]
assert v0<=v and len(v-v0)==1
item,span,_=(v-v0).pop();assert [int(t)//4233600000 for t in span]==[56097,57277]
print('Verified video insertion, previous video/audio clip spans, and',len(c),'caption text blocks.')



