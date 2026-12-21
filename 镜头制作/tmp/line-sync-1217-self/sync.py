from pathlib import Path
from fractions import Fraction
import os,sys,gzip,shutil,hashlib,copy,uuid,base64,struct,json
from lxml import etree as X
from docx import Document
w=Path(__file__).resolve().parent
os.chdir(w.parents[1])
sys.path[:0]=[str(w.parent/'line-sync-1216-weyl'),str(w.parent/'chapter-six-intuition')]
from words import clean,visible,width
from install import tree
from captions import captions,dec
T=4233600000
src=Path('讲稿_一行一屏.docx');full=Path('讲稿.docx');srt=Path('剪辑/传送门_字幕.srt');pr=Path('剪辑/传送门.prproj')
def before(p):return w/('before-'+p.name)
def same(a,b):return a.read_bytes()==b.read_bytes()
def tc(f):return f'{f//3600:02}:{f//60%60:02}:{f%60:02}'
def stamp(f):
 ms=(f*1000+30)//60
 return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def write_srt(q):
 return ('\r\n\r\n'.join(f'{i+1}\r\n{stamp(a)} --> {stamp(b)}\r\n{t}' for i,(a,b,t) in enumerate(q))+'\r\n').encode('utf-8-sig')
def reword(block,tx):
 b=block.find('FormattedTextData');s=base64.b64decode(b.text)
 old=dec(s).encode('utf8');i=s.index(old);raw=tx.encode('utf8')
 assert s.count(old)==1 and int.from_bytes(s[i-4:i],'little')==len(old) and not any(s[i+len(old):])
 data=bytearray(s[:i-4]+struct.pack('<I',len(raw))+raw+b'\0')
 data.extend(b'\0'*(-len(data)%4));struct.pack_into('<I',data,0,len(data)-12)
 assert dec(data)==tx and s[4:i-4]==data[4:i-4]
 b.text=base64.b64encode(data).decode('ascii')
 b.set('BinaryHash',str(uuid.UUID(hashlib.md5(data).hexdigest()[:24]+f'{len(data)+12:08x}')))
def shiftf(f):return f+delta if f>=old[487][0] else f
def shifted(t):return t+delta*T if t>=old[487][0]*T else t
def schedule():
 assert same(src,before(src))
 assert texts[:487]+texts[489:]==[x[-1] for x in old] and len(old)==599
 assert [width(z) for z in texts[487:489]]==[11.5,22] and [i for i,x in enumerate(texts) if width(x)>30]==[476]
 assert clean(''.join(p.text for p in Document(w/full.name).paragraphs))==''.join(texts)
 # Preserve the preceding cut and use the mouth coincidence as the first new caption boundary.
 last=old[486];zero=137555-1817
 assert last[:2]==(137834,138138) and old[493][0]==139713 and old[493][1]==140037
 ins=round((zero+old[493][1]+delta)/2)
 assert ins==last[1]-2
 cut=last[1]+round(Fraction(23*150,23)+30)
 new=old[:486]+[(last[0],ins,last[2]),(ins,cut,texts[487]),(cut,last[1]+delta,texts[488])]+[(a+delta,b+delta,v) for a,b,v in old[487:]]
 assert [o[2] for o in new]==texts and new[-1][1]==168729+delta
 assert [b[0]-a[1] for a,b in zip(new,new[1:]) if b[0]!=a[1]]==[b[0]-a[1] for a,b in zip(old,old[1:]) if b[0]!=a[1]]
 assert all(a[1]<=b[0] for a,b in zip(new,new[1:]))
 return new
def build(source,position):
 root,vs,ms,cs,ot=tree(source)
 assert captions(source)==old
 ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')};uid={v.get('ObjectUID'):v for v in root if v.get('ObjectUID')}
 seq=next(v for v in root.findall('Sequence') if v.findtext('Name')=='传送门')
 tracks=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
 def item(x):return ids[x.get('ObjectRef')]
 def refs(tr):return tr.findall('.//ClipItems/TrackItems/TrackItem')
 def nodes(ref):
  it=item(ref);sub=item(it.find('.//SubClip'))
  return it,item(it.find('.//Components')),sub,item(sub.find('Clip')),item(it.find('.//BlockVectorItem'))
 def clone(r):
  group=copy.deepcopy(nodes(r));start=max(map(int,ids))+1
  remap={obj.get('ObjectID'):str(start+i) for i,obj in enumerate(group)}
  for obj in group:
   obj.set('ObjectID',remap[obj.get('ObjectID')]);ids[obj.get('ObjectID')]=obj
   for k in obj.iter():
    if k.get('ObjectRef') in remap:k.set('ObjectRef',remap[k.get('ObjectRef')])
    if k.tag=='ClipID':k.text=str(uuid.uuid4())
   root.append(obj)
  q=copy.deepcopy(r);q.set('ObjectRef',group[0].get('ObjectID'))
  return q
 tr,=[tr for tr in tracks if tr.tag=='CaptionDataClipTrack']
 cr=refs(tr);assert len(cr)==599
 targets=cr[:487]+[clone(cr[486]),clone(cr[486])]+cr[487:]
 cr[0].getparent()[:]=targets
 for j,ref in enumerate(targets):
  if j<486:continue
  ref.set('Index',str(j))
  it,_,_,cl,block=nodes(ref);a,b,tx=new[j]
  it.find('.//TrackItem/Start').text=str(a*T);it.find('.//TrackItem/End').text=str(b*T)
  if j in (486,487,488):
   assert cl.findtext('.//InPoint')=='0'
   cl.find('.//OutPoint').text=str((b-a)*T)
   if j>486:reword(block,tx)
 for tr in tracks:
  if tr.tag=='VideoClipTrack':
   for r in refs(tr):
    it=item(r).find('.//TrackItem')
    if int(it.findtext('End'))<=old[487][0]*T:continue
    assert int(it.findtext('Start'))>=old[487][0]*T
    for prop in ['Start','End']:
     el=it.find(prop);el.text=str(shifted(int(el.text)))
  assert all(int(item(r).findtext('.//End'))<old[487][0]*T for r in tr.findall('.//TransitionItems/TrackItems/TrackItem'))
 for n in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
  if n.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
   dur=n.find('OriginalDuration')
   if dur is not None:
    assert int(dur.text)==old[-1][1]*T
    dur.text=str(new[-1][1]*T)
 for key in ['MZ.InPoint','MZ.OutPoint','MZ.WorkInPoint','MZ.WorkOutPoint','Monitor.ProgramZoomOut','TL.SQVisibleBaseTime']:
  el=seq.find('Node/Properties/'+key)
  if el is not None:el.text=str(shifted(int(el.text)))
 pos=shifted(position)
 seq.find('Node/Properties/MZ.EditLine').text=str(pos)
 (w/'restore.txt').write_text(str(pos),'ascii')
 (w/'stage.prproj').write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
 (w/srt.name).write_bytes(write_srt(new))
 (w/'cues.json').write_text(json.dumps(new,ensure_ascii=False,indent=1),'utf8')
 print('cut times, end exclusive')
 for i in [485,486,487,488,489,494,495,496,600]:
  a,b,z=new[i];print(i+1,tc(a),tc(b),b-a,z)
def verify(source,dest,word,sub):
 assert captions(dest)==new and write_srt(new)==sub.read_bytes()
 assert ''.join(texts)==clean(''.join(p.text for p in Document(word).paragraphs))
 assert same(src,before(src))
 a,av,am,ac,at=tree(source);b,bv,bm,bc,bt=tree(dest)
 assert len(b)==len(a)+10 and am==bm and at==bt and len(ac)+2==len(bc)==601
 assert ac[:486]==bc[:486] and ac[487:]==bc[489:] and ac[486][:3]==bc[486][:3]
 for j in (486,487,488):assert bc[j][2:]==[0,(new[j][1]-new[j][0])*T]
 assert [[(z,shifted(x),shifted(y),ip,op,uid) for z,x,y,ip,op,uid in tr] for tr in av]==bv
 assert all(b[1]>=a[2] for tr in bv for a,b in zip(tr,tr[1:]))
 print('verified',len(new),'cues',len(am),'media',sum(map(len,av)),'clips, shifted',sum(x>=old[487][0]*T for tr in av for _,x,*_ in tr))
def main():
 for f in (srt,full):assert same(f,before(f))
 commit='--install' in sys.argv
 source=w/'saved-before.prproj' if commit else before(pr)
 if commit:
  assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
  if not source.exists():shutil.copy2(pr,source)
  assert same(pr,source)
 pos=int((w/'position.txt').read_text('utf-8-sig')) if commit else 137572*T
 build(source,pos)
 verify(source,w/'stage.prproj',w/full.name,w/srt.name)
 if not commit:return
 done=[]
 try:
  for f,staged,prev in [(full,w/full.name,before(full)),(srt,w/srt.name,before(srt)),(pr,w/'stage.prproj',source)]:
   ready=w/('put-'+f.name);shutil.copy2(staged,ready)
   assert same(f,prev)
   os.replace(ready,f);done.append((f,prev))
  verify(source,pr,full,srt)
 except BaseException:
  for f,prev in done:shutil.copy2(prev,f)
  raise
 print('Installed and validated on disk.')
if __name__=='__main__':
 texts=visible(Document(src));old=captions(before(pr))
 delta=round(sum(Fraction(round(width(t)*2)*150,23)+30 for t in texts[487:489]))
 new=schedule()
 main()
