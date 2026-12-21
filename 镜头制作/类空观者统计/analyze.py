from pathlib import Path
import gzip,xml.etree.ElementTree as E,base64,struct,json,re,unicodedata,collections
import numpy as np
import soundfile as sf
P=Path(r'D:\类空观者\视频，音频，剪辑\类空观者_人声统一_v2音色修正.prproj'); O=Path(r'D:\传送门\类空观者统计'); T=254016000000
r=E.fromstring(gzip.decompress(P.read_bytes())); ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')}; uids={x.get('ObjectUID'):x for x in r if x.get('ObjectUID')}
def textof(b):
 raw=base64.b64decode(b.findtext('FormattedTextData')); candidates=[]
 for i in range(len(raw)-4):
  n=struct.unpack_from('<I',raw,i)[0]
  if n and i+4+n<len(raw) and raw[i+4+n]==0:
   try: s=raw[i+4:i+4+n].decode('utf8')
   except: continue
   if any('\u4e00'<=c<='\u9fff' for c in s) and all(c.isprintable() or c in '\r\n\t' for c in s): candidates.append(s)
 assert candidates
 return max(candidates,key=len)
def count(s): return sum(unicodedata.category(c)[0] not in 'PZC' for c in s)
caps=[]
for ref in r.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem'):
 x=ids[ref.get('ObjectRef')]; s='\n'.join(textof(ids[b.get('ObjectRef')]) for b in x.findall('./BlockVector/BlockVectorItem'))
 caps.append(dict(start=int(x.findtext('.//Start'))/T,end=int(x.findtext('.//End'))/T,text=s,chars=count(s),visible=sum(not c.isspace() for c in s)))
caps.sort(key=lambda c:c['start'])
print('CAPTIONS',len(caps),caps[:3],caps[-3:])
clips=[]
for ti,track in enumerate(r.findall('AudioClipTrack')):
 for ref in track.findall('.//TrackItems/TrackItem'):
  x=ids[ref.get('ObjectRef')]; sub=ids[x.find('.//SubClip').get('ObjectRef')]; clip=ids[sub.find('Clip').get('ObjectRef')]; source=ids[clip.find('.//Source').get('ObjectRef')]; media=uids[source.find('.//Media').get('ObjectURef')]
  c=dict(track=ti,start=int(x.findtext('.//Start'))/T,end=int(x.findtext('.//End'))/T,inp=int(clip.findtext('.//InPoint','0'))/T,out=clip.findtext('.//OutPoint'),path=media.findtext('FilePath'),name=sub.findtext('Name')); clips.append(c)
print('TRACK PATHS',[(i,list(dict.fromkeys(c['path'] for c in clips if c['track']==i))[:4]) for i in range(3)])
(O/'captions.json').write_text(json.dumps(caps,ensure_ascii=False,indent=2),encoding='utf8'); (O/'clips.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2),encoding='utf8')
# Reconstruct narration only, preserving timeline cuts and source offsets.
voice=[c for c in clips if c['track']==2]; SR=16000; audio=np.zeros(round(max(c['end'] for c in voice)*SR)+SR,dtype=np.float32)
from scipy.signal import resample_poly
cache={}
for c in voice:
 if c['path'] not in cache:
  x,sr=sf.read(c['path'],dtype='float32',always_2d=True); x=x.mean(axis=1); cache[c['path']]=resample_poly(x,SR,sr)
 x=cache[c['path']]; a=round(c['start']*SR); n=round(c['end']*SR)-a; b=round(c['inp']*SR); seg=x[b:b+n]
 assert len(seg)>=n-2,(c,len(seg),n)
 audio[a:a+len(seg)]+=seg
# 10ms energy frames; adaptive threshold, with no removal of short within-word gaps.
H=160; db=20*np.log10(np.sqrt(np.mean(audio[:len(audio)//H*H].reshape(-1,H)**2,axis=1))+1e-10)
# Build subtitle-derived sentence boundaries; intra-screen punctuation has approximate timing.
units=[]; parts=[]
for ci,c in enumerate(caps):
 pieces=re.findall(r'.*?[。！？](?:[”’])?|.+$',c['text']); offset=0; total=max(1,count(c['text']))
 for piece in pieces:
  n=count(piece); start=c['start']+(c['end']-c['start'])*offset/total; offset+=n; end=c['start']+(c['end']-c['start'])*offset/total
  parts.append(dict(text=piece,start=start,end=end,chars=n,screen=ci+1))
  if re.search('[。！？][”’]?$',piece) or ci+1 in (90,168):
   units.append(dict(start=parts[0]['start'],end=end,text=''.join(p['text'] for p in parts),chars=sum(p['chars'] for p in parts),screens=[parts[0]['screen'],ci+1])); parts=[]
if parts: units.append(dict(start=parts[0]['start'],end=parts[-1]['end'],text=''.join(p['text'] for p in parts),chars=sum(p['chars'] for p in parts),screens=[parts[0]['screen'],parts[-1]['screen']]))
def runs(mask):
 z=np.diff(np.r_[False,mask,False].astype(int)); return list(zip(np.flatnonzero(z==1),np.flatnonzero(z==-1)))
def evaluate(gate):
 active=db>gate
 # suppress isolated energy blips under 30 ms
 for a,b in runs(active):
  if b-a<3: active[a:b]=False
 silence=[(a/100,b/100) for a,b in runs(~active) if b-a>=12]
 # Choose nearby pause for every grammatical boundary, inside captions as well.
 boundaries=[]
 for i in range(len(units)-1):
  l=units[i]['end']; rr=units[i+1]['start']; target=(l+rr)/2
  candidates=[(a,b) for a,b in silence if a<=target+1 and b>=target-1]
  if candidates:
   a,b=min(candidates,key=lambda ab:abs((ab[0]+ab[1])/2-target)); boundaries.append((a+b)/2)
  else: boundaries.append(target)
 edges=[max(0,units[0]['start']-1)]+boundaries+[min(len(active)/100,units[-1]['end']+1)]
 rows=[]
 for i,u in enumerate(units):
  a=round(edges[i]*100); b=round(edges[i+1]*100); hit=np.flatnonzero(active[a:b]); assert len(hit),(i,u)
  first=(a+hit[0])/100; last=(a+hit[-1]+1)/100
  rows.append(dict(**u,speech_start=first,speech_end=last,duration=last-first,cps=u['chars']/(last-first)))
 return rows,active,silence
results={}
for gate in [-45,-40,-35]:
 rows,active,silence=evaluate(gate); dur=sum(x['duration'] for x in rows); results[str(gate)]=dict(seconds=dur,cps=sum(c['chars'] for c in caps)/dur)
rows,active,silence=evaluate(-40)
N=np.array([c['chars'] for c in caps]); V=np.array([c['visible'] for c in caps]); rates=np.array([x['cps'] for x in rows])
summary=dict(project=str(P),screens=len(caps),characters=int(N.sum()),sentences=len(rows),sensitivity=results,length_stats=dict(mean=float(N.mean()),median=float(np.median(N)),min=int(N.min()),max=int(N.max()),quantiles=dict(zip(['p10','p25','p75','p90','p95'],map(float,np.percentile(N,[10,25,75,90,95]))))),visible_stats=dict(mean=float(V.mean()),median=float(np.median(V)),min=int(V.min()),max=int(V.max())),histogram=[dict(range=f'{a}–{b}',count=int(((N>=a)&(N<=b)).sum()),percent=float(((N>=a)&(N<=b)).mean()*100)) for a,b in [(1,5),(6,10),(11,15),(16,20),(21,25),(26,30),(31,35),(36,40)]],rate_quantiles=dict(zip(['p10','p25','p50','p75','p90'],map(float,np.percentile(rates,[10,25,50,75,90])))),caption_seconds=sum(c['end']-c['start'] for c in caps))
(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8'); (O/'sentences.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
import csv
for name,data in [('字幕逐屏',caps),('句内语速估计',rows)]:
 with (O/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=data[0].keys());w.writeheader();w.writerows(data)
print(json.dumps(summary,ensure_ascii=False,indent=2)); print('EXTREMES',sorted(rows,key=lambda x:x['cps'])[:3],sorted(rows,key=lambda x:x['cps'])[-3:])
