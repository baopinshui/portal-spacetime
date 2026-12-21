from pathlib import Path
from lxml import etree as E
import base64,gzip,hashlib,uuid,shutil,os,sys
sys.path.insert(0,'tmp/line-sync-1204')
from examine import get,dec
wd=Path(__file__).resolve().parent;p=Path('剪辑/传送门.prproj');s=p.with_name('传送门_字幕.srt')
old='如果有想观众要深入研究这个时空的性质，';new=old.replace('有想观众要','有观众想要')
def patch():
 for f in [p,s]:
  bak=wd/('before-caption-'+f.name)
  assert not bak.exists()
  shutil.copy2(f,bak)
 r=E.fromstring(gzip.decompress(p.read_bytes()));ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')}
 edits=0
 for ref in r.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem'):
  item=ids[ref.get('ObjectRef')];fd=ids[item.find('BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData');raw=base64.b64decode(fd.text)
  if dec(raw)!=old:continue
  assert int(item.findtext('.//Start'))==73159*4233600000
  assert raw.count(old.encode())==1
  newraw=raw.replace(old.encode(),new.encode());assert len(newraw)==len(raw)
  fd.text=base64.b64encode(newraw).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(newraw).hexdigest()[:24]+f'{len(newraw)+12:08x}')))
  edits+=1
 assert edits==1
 out=wd/'new.prproj';out.write_bytes(gzip.compress(E.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0))
 prev=get(p);updated=get(out)
 assert len(prev)==len(updated)==490 and all((a[:2]==b[:2] and dec(base64.b64decode(a[2])).replace(old,new)==dec(base64.b64decode(b[2]))) for a,b in zip(prev,updated))
 data=s.read_bytes();assert data.count(old.encode())==1
 (wd/'new.srt').write_bytes(data.replace(old.encode(),new.encode()))
def publish():
 for f in [p,s]:
  assert f.read_bytes()==(wd/('before-caption-'+f.name)).read_bytes(),f
 for staged,final in [('new.prproj',p),('new.srt',s)]:
  os.replace(wd/staged,final)
if __name__=='__main__':
 if sys.argv[1]=='stage':patch()
 elif sys.argv[1]=='publish':publish()
