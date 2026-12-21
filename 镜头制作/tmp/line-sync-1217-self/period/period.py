import sys
from pathlib import Path
wd=Path(__file__).resolve().parent
sys.path.insert(0,str(wd.parent))
from sync import *
w=wd
def orig(p):return w/('before-'+p.name)
for f in [src,full,srt]:assert same(f,orig(f))
live='--install' in sys.argv
if live:
 assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
 shutil.copy2(w/'position.txt',w/'restore.txt')
 base=w/'saved-before.prproj'
 if not base.exists():shutil.copy2(pr,base)
 assert same(base,pr)
else:base=orig(pr)
rows=captions(base)
assert rows==captions(orig(pr)) and write_srt(rows)==srt.read_bytes()
text=visible(Document(src))
assert len(text)==len(rows)==601
assert [k for k,(s,(_,_,z)) in enumerate(zip(text,rows)) if s!=z]==[488] and text[488]==rows[488][2]+'。'
assert clean(''.join(p.text for p in Document(w/full.name).paragraphs))==''.join(text)
root,vt,ms,cs,trans=tree(base)
ids={n.get('ObjectID'):n for n in root if n.get('ObjectID')}
item=ids[cs[488][0]]
block=ids[item.find('.//BlockVectorItem').get('ObjectRef')]
reword(block,text[488])
rows[488]=(*rows[488][:2],text[488])
stage=w/'stage.prproj'
stage.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
(w/srt.name).write_bytes(write_srt(rows))
def verify(proj,doc,sub):
 assert captions(proj)==rows and sub.read_bytes()==write_srt(rows)
 a=X.fromstring(gzip.decompress(base.read_bytes()))
 b=X.fromstring(gzip.decompress(proj.read_bytes()))
 assert len(a)==len(b) and [m.tag for n,m in zip(a,b) if X.tostring(n)!=X.tostring(m)]==['Block']
 assert same(src,orig(src)) and clean(''.join(p.text for p in Document(doc).paragraphs))==''.join(text)
 print('601 cues match, one Block modified, all edit points unchanged',rows[488],flush=True)
verify(stage,w/full.name,w/srt.name)
if live:
 done=[]
 try:
  for dst,f,saved in [(full,w/full.name,orig(full)),(srt,w/srt.name,orig(srt)),(pr,stage,base)]:
   temp=w/('put-'+dst.name);shutil.copy2(f,temp)
   assert same(dst,saved)
   os.replace(temp,dst);done.append((dst,saved))
  verify(pr,full,srt)
 except Exception:
  for dst,f in done:shutil.copy2(f,dst)
  raise
