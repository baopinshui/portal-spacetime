from pathlib import Path
import gzip,xml.etree.ElementTree as E,base64,struct
w=Path('tmp/chapter-six-intuition');ss=Path('tmp/line-sync-1202c/read_caps.py').read_text('utf8');exec(ss[ss.index('def dec('):ss.index('caps=[')])
def captions(path):
 root=E.fromstring(gzip.decompress(Path(path).read_bytes()));by={a.get('ObjectID'):a for a in root};out=[]
 for link in root.find('CaptionDataClipTrack').findall('.//ClipItems/TrackItems/TrackItem'):
  item=by[link.get('ObjectRef')]; a=int(item.findtext('.//Start') or 0)//4233600000;b=int(item.findtext('.//End'))//4233600000
  block=by[item.find('.//BlockVectorItem').get('ObjectRef')];out.append((a,b,dec(base64.b64decode(block.findtext('FormattedTextData')))))
 return sorted(out)
if __name__=='__main__':
 for r in captions('剪辑/传送门.prproj'):
  if 77400<r[0]<79200:print(r)
