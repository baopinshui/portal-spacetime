from render import *
import gzip,xml.etree.ElementTree as ET,datetime as dt,os
import numpy as np,cv2
T=4233600000
def tc(f):return f'{f//3600:02}:{f//60%60:02}:{f%60:02}'
def tracks():
 doc=ET.fromstring(gzip.decompress((root/'剪辑/传送门.prproj').read_bytes()))
 ids={n.get('ObjectID'):n for n in doc if n.get('ObjectID')};uid={n.get('ObjectUID'):n for n in doc if n.get('ObjectUID')}
 seq=next(e for e in doc.findall('Sequence') if e.findtext('Name')=='传送门')
 tr=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
 rows=[]
 def ref(e):return ids[e.get('ObjectRef')]
 for v,track in enumerate(t for t in tr if t.tag=='VideoClipTrack'):
  for item in track.findall('.//ClipItems/TrackItems/TrackItem'):
   it=ref(item);sc=ref(it.find('.//SubClip'));cl=ref(sc.find('Clip'));src=ref(cl.find('.//Source'));media=src.find('.//Media')
   p=Path(uid[media.get('ObjectURef')].findtext('FilePath')) if media is not None else Path('nested')
   a,b,o=[int(e.findtext('.//'+t) or 0)//T for e,t in [(it,'Start'),(it,'End'),(cl,'InPoint')]]
   timestamp=dt.datetime.fromtimestamp(p.stat().st_mtime).strftime('%m%d-%H%M') if p.is_file() else '-'
   rows.append([v+1,a,b,o,str(p),timestamp,it.findtext('.//IsDisabled')])
 return rows
def read():return json.loads((w/'clips.json').read_text('utf8'))
if __name__=='__main__':
 rows=tracks()
 (w/'clips.json').write_text(json.dumps(rows,ensure_ascii=False,indent=1),'utf8')
 print('clips',len(rows),'unlinked',sum(r[5]=='-' for r in rows))
 for j,(v,a,b,o,p,stamp,off) in enumerate(rows):
  if stamp>='1215-1630' and (p.endswith('.mp4') or v==1 or v>1 and not any(key in p for key in ('场景参数','逐帧无损'))):
   print(j,v,tc(a),tc(b),o,Path(p).name)
