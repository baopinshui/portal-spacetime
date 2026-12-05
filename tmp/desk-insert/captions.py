import sys
sys.path.insert(0,'tmp/caption-font')
from scancap import *
r=E.fromstring(gzip.decompress(p.read_bytes()));a,b=get(r);ids={x.get('ObjectID'):x for x in r}
for ref,cap in zip(r.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem'),a):
 item=ids[ref.get('ObjectRef')];start=int(item.findtext('.//Start'))//4233600000;end=int(item.findtext('.//End'))//4233600000
 if 10900<start<14200:
  raw=base64.b64decode(cap.text);print(start,end,f.read_string(raw,288+f.u32(raw,288)))
