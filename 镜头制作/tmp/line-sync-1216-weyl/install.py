from pathlib import Path
from collections import Counter
import sys, os, gzip, json, shutil, hashlib
from lxml import etree as E
from words import check, w, base, linefile, wholefile
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
pr=base/'剪辑/传送门.prproj';srt=base/'剪辑/传送门_字幕.srt';full=base/wholefile;source=base/linefile
T=4233600000
def data(n):return json.loads((w/n).read_text('utf8'))
def tree(file):
 rt=E.fromstring(gzip.decompress(file.read_bytes()))
 ix={e.get('ObjectID'):e for e in rt if e.get('ObjectID')}
 uv={e.get('ObjectUID'):e for e in rt if e.get('ObjectUID')}
 seq=next(e for e in rt.findall('Sequence') if e.findtext('Name')=='传送门')
 tracks=[uv[l.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for l in ix[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
 vt=[];media=[];cap=[];ot=[]
 def ref(e):return ix[e.get('ObjectRef')]
 for tr in tracks:
  items=tr.findall('.//ClipItems/TrackItems/TrackItem')
  assert [int(r.get('Index')) for r in items]==list(range(len(items)))
  if tr.tag=='VideoClipTrack':
   v=[]
   for r in items:
    it=ref(r);sc=ref(it.find('.//SubClip')); cl=ref(sc.find('Clip'))
    a=int(it.findtext('.//Start') or '0');b=int(it.findtext('.//End'));ip=int(cl.findtext('.//InPoint') or '0');op=int(cl.findtext('.//OutPoint') or '0')
    v.append((sc.findtext('Name'),a,b,ip,op,sc.find('MasterClip').get('ObjectURef')))
   vt.append(v)
  elif tr.tag=='CaptionDataClipTrack':
   for r in items:
    it=ref(r);sc=ref(it.find('.//SubClip'));cl=ref(sc.find('Clip'))
    tx=ref(it.find('.//BlockVectorItem')).findtext('FormattedTextData')
    cap.append([it.get('ObjectID'),tx,int(cl.findtext('.//InPoint') or 0),int(cl.findtext('.//OutPoint') or 0)])
  elif tr.tag=='AudioClipTrack':assert not items
  ot.extend((t.get('Index'),ref(t).findtext('.//Start'),ref(t).findtext('.//End')) for t in tr.findall('.//TransitionItems/TrackItems/TrackItem'))
 media=set(e.get('ObjectURef') for e in rt.xpath('./ClipProjectItem//MasterClip'))
 return rt,vt,media,cap,ot
def verify(src,dest,after=False):
 text=check(source,full if after else w/wholefile)
 old=captions(src);new=captions(dest)
 assert len(new)==599 and len(old)==531 and [list(z) for z in new]==data('cues.json')
 assert [t for a,b,t in new]==text
 order=data('order.json')
 assert sorted(n for n in order if n)==list(range(1,532))
 a,av,am,ac,at=tree(src)
 b,bv,bm,bc,bt=tree(dest)
 assert len(av)==len(bv)==6 and at==bt and len(bt)==3
 assert am==bm and len(am)>0
 assert all(new[j][1]-new[j][0]==old[n-1][1]-old[n-1][0] for j,n in enumerate(order) if n)
 for j,n in enumerate(order):
  if n:
   if not after:assert ac[n-1][0]==bc[j][0]
   assert ac[n-1][2:]==bc[j][2:]
   if old[n-1][2]==new[j][2]:assert ac[n-1][1]==bc[j][1]
  else:assert bc[j][2:]==[0,(new[j][1]-new[j][0])*T]
 srttext=(srt if after else w/srt.name).read_text('utf-8-sig').strip().split('\n\n')
 def frame(x):
  h,m,t=map(float,x.replace(',','.').split(':'));return round(((h*60+m)*60+t)*60)
 assert len(srttext)==599
 for i,chunk in enumerate(srttext):
  n,t,z=chunk.split('\n',2);assert int(n)==i+1
  assert (*[frame(p) for p in t.split(' --> ')],z)==new[i],(i,n,z,new[i])
 assert all(a[1]<=b[0] for a,b in zip(new,new[1:]))
 assert [a[0]-q[1] for q,a in zip(new,new[1:]) if a[0]!=q[1]]==[a[0]-q[1] for q,a in zip(old,old[1:]) if a[0]!=q[1]]
 diffa=(new[443][0]-old[499][0])*T;diffb=(new[517][0]-old[434][0])*T
 moved=0;dropped=[]
 for v,(ot,nt) in enumerate(zip(av,bv),1):
  rows=[]
  for name,start,end,ip,op,master in ot:
   if (122743*T<=start<124029*T) or (138904*T<=start<140073*T):
    assert master in bm;dropped.append((v,name));continue
   if start>=140073*T:z=diffa
   elif start>=124029*T:z=diffb
   else:z=0
   if z:moved+=1
   rows.append((name,start+z,end+z,ip,op,master))
  assert sorted(rows,key=lambda z:z[1])==nt,(v,len(rows),len(nt))
 assert moved==71 and len(dropped)==8
 assert [len(x) for x in bv]==[355,159,47,6,2,3]
 if not after:
  assert len(b)==len(a)+68*5
  modified=Counter(x.tag for x,y in zip(a,b) if E.tostring(x)!=E.tostring(y))
  assert set(modified)<={'CaptionDataClipTrack','CaptionDataClipTrackItem','Sequence','VideoSequenceSource','AudioSequenceSource','VideoClipTrack','VideoClipTrackItem',b.find('CaptionDataClipTrackItem').find('.//BlockVectorItem').tag, next(e.tag for e in b if e.find('./FormattedTextData') is not None)},modified
  assert modified['VideoClipTrackItem']==71 and modified['VideoClipTrack']==3
  print('changes',modified)
 print('Verified:',len(text),'captions /',len(am),'media project items /',moved,'moved /',len(dropped),'off track /',sum(map(len,bv)),'video items')
def install():
 assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
 assert hashlib.sha256(pr.read_bytes()).hexdigest()==(w/'base.sha256').read_text()
 for f in (full,srt):assert f.read_bytes()==(w/('before-'+f.name)).read_bytes()
 saved=w/'saved-before.prproj'
 if not saved.exists():shutil.copy2(pr,saved)
 assert saved.read_bytes()==pr.read_bytes()
 pair=[(w/wholefile,full),(w/srt.name,srt),(w/'stage.prproj',pr)]
 for tmp,dst in pair:shutil.copy2(tmp,w/('put-'+dst.name))
 done=[]
 try:
  for tmp,dst in pair:
   os.replace(w/('put-'+dst.name),dst);done.append(dst)
   assert tmp.read_bytes()==dst.read_bytes()
  verify(saved,pr,True)
 except Exception:
  for f in done:shutil.copy2(saved if f==pr else w/('before-'+f.name),f)
  raise
 print('Installed D drive')
if __name__=='__main__':
 if '--after' in sys.argv:verify(w/'saved-before.prproj',pr,True)
 else:
  verify(pr,w/'stage.prproj')
  if '--install' in sys.argv:install()
