from pathlib import Path
import os,sys,json,gzip,xml.etree.ElementTree as E,re,collections,subprocess as sp
w=Path(__file__).resolve().parent
root=w.parents[1];project=root/'剪辑/传送门.prproj';srt=root/'剪辑/传送门_字幕.srt'
ff=next((Path.home()/'AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
T=4233600000
def tc(i):return f'{i//3600:02}:{i//60%60:02}:{i%60:02}'
def fmt(i):return tc(i)[:5]
def frame(t):
 m,s,f=map(int,t.split(':'));return m*3600+s*60+f
def scan():
 r=E.fromstring(gzip.decompress(project.read_bytes()))
 ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};uid={x.get('ObjectUID'):x for x in r if x.get('ObjectUID')}
 seq=next(x for x in r.findall('Sequence') if x.findtext('Name')=='传送门')
 def ref(x):return ids[x.get('ObjectRef')]
 tr=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ref(g).findall('TrackGroup/Tracks/Track')]
 lst=[];ch=0
 for t in tr:
  items=t.findall('.//ClipItems/TrackItems/TrackItem')
  print(t.tag,len(items),t.findtext('.//IsMuted'))
  if t.tag!='VideoClipTrack':continue
  ch+=1
  for link in items:
   it=ref(link);sub=ref(it.find('.//SubClip'));cl=ref(sub.find('Clip'));src=ref(cl.find('.//Source'));med=src.find('.//Media')
   p=Path(uid[med.get('ObjectURef')].findtext('FilePath')) if med is not None else Path('nested')
   a,b,o,h=[round(int(e.findtext('.//'+z) or 0)/T) for e,z in [(it,'Start'),(it,'End'),(cl,'InPoint'),(cl,'OutPoint')]]
   lst.append((ch,a,b,o,h,str(p),it.findtext('.//IsDisabled'),sub.findtext('Name')))
 print('missing',[(i,r[-1]) for i,r in enumerate(lst) if not Path(r[5]).is_file()][:10])
 print('off',[(i,r[-1]) for i,r in enumerate(lst) if r[6] not in [None,'false']][:15])
 print('speed',[(i,p[1]-p[2]+p[4]-p[3])for i,p in enumerate(lst) if p[2]-p[1]!=p[4]-p[3]][:25])
 (w/'rows.json').write_text(json.dumps(lst,ensure_ascii=False),'utf8')
 for ch in range(1,7):
  lines=[f'{i} {tc(a)} {tc(b)} {abbr(Path(p).stem)}' for i,(v,a,b,o,h,p,d,s) in enumerate(lst) if ch==v]
  (w/f'v{ch}.txt').write_text('\n'.join(lines),'utf8')
 sys.path.insert(0,str(root/'tmp/chapter-six-intuition'));os.chdir(root)
 from captions import captions
 cues=captions(project)
 (w/'cues.json').write_text(json.dumps(cues,ensure_ascii=False),'utf8')
 print('end',tc(cues[-1][1]),'gaps',[(tc(q[1]),tc(s[0])) for q,s in zip(cues,cues[1:]) if s[0]!=q[1]])
def abbr(p):return re.sub(r'^(\d+_)?第.节_|_光谱渐变|_场景参数_.*$','',p)
if __name__=='__main__':scan()
rows=json.loads((w/'rows.json').read_text('utf8'));cues=json.loads((w/'cues.json').read_text('utf8'))
def listing(a,b):print('\n'.join(f'{i} {fmt(x)} {abbr(Path(p).stem)}'for i,(v,x,y,o,h,p,d,s) in enumerate(rows) if a<=i<b))
def sub(a,b):print('\n'.join(f'{tc(x)} {t}' for x,y,t in cues if a<=x<b))
