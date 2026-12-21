from pathlib import Path
from lxml import etree as E
import gzip,os,shutil
d=Path('tmp/line-sync-1204');p=Path('剪辑/传送门.prproj');s=Path('剪辑/传送门_字幕.srt')
def xml(f):return E.fromstring(gzip.decompress(f.read_bytes()))
old=xml(d/('before-'+p.name));live=xml(p);new=xml(d/p.name)
for tag in ['MZ.BuildVersion.Modified','MZ.EditLine']:
 orig=old.findall('.//'+tag);cur=live.findall('.//'+tag);rev=new.findall('.//'+tag)
 assert len(orig)==len(cur)==len(rev)
 for a,b,c in zip(orig,cur,rev):
  if a.text!=b.text:
   assert c.text==a.text
   c.text=b.text;a.text=b.text
assert E.tostring(old)==E.tostring(live),'Live project changed'
assert (d/('before-'+s.name)).read_bytes()==s.read_bytes()
shutil.copy2(p,d/'before-close.prproj')
(d/'install.prproj').write_bytes(gzip.compress(E.tostring(new,encoding='utf8',xml_declaration=True),mtime=0))
