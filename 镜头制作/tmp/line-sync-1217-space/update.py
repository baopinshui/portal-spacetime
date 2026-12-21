from pathlib import Path
import sys,os,shutil,zipfile,gzip,json
from fractions import Fraction
from lxml import etree as X
from docx import Document
w=Path(__file__).resolve().parent
os.chdir(w.parents[1])
sys.path[:0]=[str(w.parent/'line-sync-1217-self'),str(Path.home()/'.codex/plugins/cache/openai-primary-runtime/documents/26.1215.10338/skills/documents/scripts')]
from sync import src,full,pr,srt,tree,visible,clean,captions,reword,write_srt,T,tc,width
from docx_ooxml_patch import replace_plain_text
def before(f):return w/('before-'+f.name)
def same(a,b):return a.read_bytes()==b.read_bytes()
def backup():
 for f in [src,full,srt,pr]:
  if not before(f).exists():shutil.copy2(f,before(f))
def data():
 assert same(src,before(src))
 text=visible(Document(src));orig=captions(before(pr))
 assert len(orig)==len(text)==601 and before(srt).read_bytes()==write_srt(orig)
 assert [j for j,x in enumerate(orig) if x[2]!=text[j]]==[490]
 assert orig[490][2]=='这与optozorax的结论一致，'
 assert text[490]=='在空间上，这大致符合optozorax的结论，'
 assert [j for j,z in enumerate(text) if width(z)>30]==[476]
 # Keep the actual camera cues at either end. Only the pauses in between change.
 left=orig[490][0];right=orig[494][0]
 assert (left,right)==(138965,139972)
 times=[Fraction(int(width(text[j])*2)*150,23) for j in range(490,494)]
 pause=(right-left-sum(times))/4
 assert 12<pause<30
 new=orig.copy()
 for k in range(4):
  start=left+round(sum(times[:k])+k*pause)
  end=left+round(sum(times[:k+1])+(k+1)*pause)
  new[490+k]=(start,end,text[490+k])
 assert [z[2] for z in new]==text
 assert new[494:]==orig[494:] and new[495][:2]==(140210,140534)
 assert all(a[1]==b[0] for a,b in zip(new[489:494],new[490:495]))
 return orig,new
def word(orig,new):
 doc=Document(before(full))
 assert clean(''.join(p.text for p in doc.paragraphs))==''.join(x[2] for x in orig)
 p,=[p for p in doc.paragraphs if orig[490][2] in p.text]
 replace_plain_text(p._p,orig[490][2],new[490][2])
 assert clean(''.join(p.text for p in doc.paragraphs))==''.join(x[2] for x in new)
 # Retain the original zip members, headers and run properties exactly.
 with zipfile.ZipFile(before(full)) as source,zipfile.ZipFile(w/full.name,'w') as out:
  for m in source.infolist():
   buf=source.read(m)
   if m.filename=='word/document.xml':
    a,b=[x[490][2].encode('utf8') for x in (orig,new)]
    assert buf.count(a)==1
    buf=buf.replace(a,b)
   out.writestr(m,buf)
 assert [p.text for p in doc.paragraphs]==[p.text for p in Document(w/full.name).paragraphs]
def build(source,orig,new,pos):
 assert captions(source)==orig
 root,vt,media,caps,trans=tree(source)
 ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')}
 def ref(e):return ids[e.get('ObjectRef')]
 for i in range(490,494):
  item=ids[caps[i][0]]
  cl=ref(ref(item.find('.//SubClip')).find('Clip'))
  assert int(cl.findtext('.//InPoint') or 0)==0
  a,b,t=new[i]
  item.find('.//TrackItem/Start').text=str(a*T)
  item.find('.//TrackItem/End').text=str(b*T)
  cl.find('.//OutPoint').text=str((b-a)*T)
  if i==490:reword(ref(item.find('.//BlockVectorItem')),t)
  print(i+1,tc(a),tc(b),b-a,t)
 seq,=[n for n in root.findall('Sequence') if n.findtext('Name')=='传送门']
 seq.find('Node/Properties/MZ.EditLine').text=str(pos)
 (w/'restore.txt').write_text(str(pos),'ascii')
 (w/'stage.prproj').write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
 (w/srt.name).write_bytes(write_srt(new))
 (w/'cues.json').write_text(json.dumps(new,ensure_ascii=False,indent=1),'utf8')
def verify(source,dest,docfile,sub,new):
 assert captions(dest)==new and write_srt(new)==sub.read_bytes()
 assert [t for _,_,t in new]==visible(Document(src))
 assert clean(''.join(p.text for p in Document(docfile).paragraphs))==''.join(t for _,_,t in new)
 a,av,am,ac,at=tree(source);b,bv,bm,bc,bt=tree(dest)
 assert len(a)==len(b) and av==bv and am==bm and at==bt
 assert ac[:490]==bc[:490] and ac[494:]==bc[494:]
 for i in range(490,494):
  assert ac[i][0]==bc[i][0] and (i==490 or ac[i][1]==bc[i][1])
  assert bc[i][2:]==[0,(new[i][1]-new[i][0])*T]
 print('verified',len(bc),'subtitles',sum(map(len,bv)),'clips',len(bm),'media',len(bt),'transitions')
def main(commit=False):
 backup()
 orig,new=data()
 assert same(full,before(full)) and same(srt,before(srt))
 if not commit:word(orig,new)
 source=before(pr)
 pos=139030*T
 if commit:
  assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
  source=w/'saved-before.prproj'
  assert not source.exists()
  shutil.copy2(pr,source)
  pos=int((w/'position.txt').read_text('utf-8-sig'))
 build(source,orig,new,pos)
 verify(source,w/'stage.prproj',w/full.name,w/srt.name,new)
 if not commit:return
 done=[]
 try:
  for file,staged,old in [(full,w/full.name,before(full)),(srt,w/srt.name,before(srt)),(pr,w/'stage.prproj',source)]:
   out=w/('put-'+file.name);shutil.copy2(staged,out)
   assert same(src,before(src)) and same(file,old)
   os.replace(out,file);done.append((file,old))
  verify(source,pr,full,srt,new)
 except BaseException:
  for f,prior in reversed(done):shutil.copy2(prior,f)
  raise
if __name__=='__main__':main('--install' in sys.argv)
