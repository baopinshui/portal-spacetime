from pathlib import Path
import re,base64,gzip,xml.etree.ElementTree as E,hashlib,uuid,os,sys
d=Path('tmp/outer-rim-ba')
project=Path('剪辑/传送门.prproj')
old='从门A的门框来到门B的门框；'.encode()
new='从门B的门框来到门A的门框；'.encode()
def patch(saved):
 xml=gzip.decompress(saved);root=E.fromstring(xml);ids={o.get('ObjectID'):o for o in root}
 blocks=[]
 for ref in root.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem'):
  item=ids[ref.get('ObjectRef')]
  if int(item.findtext('.//Start'))==25349*4233600000 and int(item.findtext('.//End'))==25535*4233600000:blocks.append(ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')])
 assert len(blocks)==1
 b=blocks[0];f=b.find('FormattedTextData');raw=base64.b64decode(f.text);assert raw.count(old)==1
 updated=raw.replace(old,new);h=str(uuid.UUID(hashlib.md5(updated).hexdigest()[:24]+f'{len(updated)+12:08x}')).encode()
 pattern=rb'<Block ObjectID="'+b.get('ObjectID').encode()+rb'"[^>]*>.*?</Block>'
 def sub(m):
  block=m[0];text=f.text.strip().encode();assert block.count(text)==1 and block.count(f.get('BinaryHash').encode())==1
  return block.replace(text,base64.b64encode(updated)).replace(f.get('BinaryHash').encode(),h)
 edited,num=re.subn(pattern,sub,xml,flags=re.S);assert num==1
 assert E.fromstring(edited) is not None
 return gzip.compress(edited,mtime=0)
if __name__=='__main__':
 if sys.argv[1]=='check':patch((d/'before.prproj').read_bytes());print('target verified')
 else:
  source=project.read_bytes();patched=patch(source);(d/'before-caption.prproj').write_bytes(source);temp=project.with_suffix('.caption-pending');temp.write_bytes(patched)
  if project.read_bytes()!=source:raise RuntimeError('Premiere project changed')
  os.replace(temp,project);print('one caption updated')
