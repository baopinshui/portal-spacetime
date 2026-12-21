import sys,os,shutil,uuid
from pathlib import Path
sys.path.insert(0,'tmp/line-sync-1204')
from examine import *
w=Path(__file__).resolve().parent
target=json.loads((w/'lines.json').read_text('utf8'))
before,after=260,263
assert len(rows)==len(lines)==len(target)==490 and lines==target
assert [i for i in range(len(rows)) if caps[i]!=target[i]]==list(range(before,after))
assert strip_brackets(''.join(old_doc))==''.join(target)
assert starts[before]==73636 and starts[after]==74339
def make():
 for f in (project,srt):
  bak=w/('before-caption-'+f.name)
  assert not bak.exists();shutil.copy2(f,bak)
 root=X.fromstring(gzip.decompress(project.read_bytes())); ids={x.get('ObjectID'):x for x in root if x.get('ObjectID')}
 refs=sorted(root.find('CaptionDataClipTrack').find('.//TrackItems'),key=lambda r:int(ids[r.get('ObjectRef')].findtext('.//Start')))
 # Lock the interval, preserve a half-second reading pause per cue, then allocate speaking time by weighted text length.
 weights=[Fraction(int(2*width(t)),2) for t in target[before:after]]
 start=starts[before];stop=starts[after];available=stop-start-30*len(weights)
 cuts=[start]+[start+30*k+floor(available*sum(weights[:k])/sum(weights)+Fraction(1,2)) for k in range(1,len(weights)+1)]
 assert cuts[-1]==starts[after]
 for k,i in enumerate(range(before,after)):
  item=ids[refs[i].get('ObjectRef')];fd=ids[item.find('BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData')
  raw=base64.b64decode(fd.text);old=caps[i].encode();b=target[i].encode();at=raw.index(old)
  assert raw.count(old)==1 and struct.unpack_from('<I',raw,at-4)[0]==len(old) and not any(raw[at+len(old):])
  blob=bytearray(raw[:at-4]+struct.pack('<I',len(b))+b+b'\x00');blob.extend(b'\x00'*(-len(blob)%4))
  struct.pack_into('<I',blob,0,len(blob)-12);fd.text=base64.b64encode(blob).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(blob).hexdigest()[:24]+f'{len(blob)+12:08x}')))
  sub=ids[item.find('.//SubClip').get('ObjectRef')];clip=ids[sub.find('Clip').get('ObjectRef')]
  assert clip.findtext('.//InPoint')=='0'
  lo,hi=cuts[k:k+2];item.find('.//Start').text=str(lo*T);item.find('.//End').text=str(hi*T);clip.find('.//OutPoint').text=str((hi-lo)*T)
 staged=w/'new.prproj';staged.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
 newrows=get(staged)
 assert [dec(base64.b64decode(r[2])) for r in newrows]==target and newrows[:before]==rows[:before] and newrows[after:]==rows[after:]
 def stamp(f):
  ms=(int(f)//T*1000+30)//60
  return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
 (w/'new.srt').write_bytes(('\r\n\r\n'.join(f'{i+1}\r\n{stamp(v[0])} --> {stamp(v[1])}\r\n{t}' for i,(t,v) in enumerate(zip(target,newrows)))+'\r\n').encode('utf-8-sig'))
 print('New boundaries',cuts)
 for f in (project,srt):assert f.read_bytes()==(w/('before-caption-'+f.name)).read_bytes()
 os.replace(staged,project);os.replace(w/'new.srt',srt)
if __name__=='__main__':make()
