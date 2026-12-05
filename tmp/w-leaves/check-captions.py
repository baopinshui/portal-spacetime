from pathlib import Path
import sys,xml.etree.ElementTree as E,gzip,base64
r=Path('tmp/w-leaves')
sys.path.insert(0,'tmp/caption-font');import scancap
def get(p):
 root=E.fromstring(gzip.decompress(p.read_bytes()))
 values=scancap.get(root)[0]
 ids={x.get('ObjectID'):x for x in root}
 return [(el.findtext('.//Start'),el.findtext('.//End'),value.text) for ref,value in zip(root.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem'),values) for el in [ids[ref.get('ObjectRef')]]]
a=get(r/'before.prproj');b=get(scancap.p)
assert a==b
print('Caption text and edits verified:',len(a))


