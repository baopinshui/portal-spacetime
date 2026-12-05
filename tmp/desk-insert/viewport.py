import sys,base64,zlib,gzip,xml.etree.ElementTree as E
from pathlib import Path
d=Path('tmp/desk-insert');p=Path('剪辑/传送门.prproj');r=E.fromstring(gzip.decompress(p.read_bytes()))
ids={e.get('ObjectID'):e for e in r}
for track in r.findall('VideoClipTrack'):
 for f in track.findall('.//TrackItems/TrackItem'):
  q=ids[f.get('ObjectRef')]; b=q.findtext('.//Start')
  if b and int(b)==11512*4233600000: print('disk project exact clip boundaries',q.findtext('.//End'))
for t in r.findall('CaptionDataClipTrack'):
 for items in t.findall('.//TrackItems'):items.clear()
# Preserve the project directory's relative media paths in this temporary rendering copy.
# Absolutize the relative media references when they resolve beside the real project.
for n in r.iter():
 if n.tag in ('RelativePath','RelativePathToOriginalMedia') and n.text:
  candidate=p.parent/n.text
  if candidate.exists():n.text=str(candidate.resolve())
(d/'viewport.prproj').write_bytes(gzip.compress(E.tostring(r,encoding='utf-8',xml_declaration=True)))
