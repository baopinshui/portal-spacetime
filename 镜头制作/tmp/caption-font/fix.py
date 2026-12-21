from scancap import *
import hashlib,uuid,os,shutil
d=Path('tmp/caption-font');saved=p.read_bytes();xml=gzip.decompress(saved);r=E.fromstring(xml);a,b=get(r)
old=b'MiSansVF-Demibold';new=b'MicrosoftYaHei-Bold'
def field(s):return struct.pack('<I',len(s))+s+b'\0'*(20-len(s))
data=xml
for e in a+b:
 raw=base64.b64decode(e.text);assert raw.count(field(old))==1
 out=raw.replace(field(old),field(new));assert len(out)==len(raw)
 h=str(uuid.UUID(hashlib.md5(out).hexdigest()[:24]+f'{len(out)+12:08x}'))
 before,sem=f.decode_payload(raw);after,sm=f.decode_payload(out)
 before['font_names']=[new.decode()];sem['font']=new.decode()
 assert before==after and sem==sm
 start=b'<'+e.tag.encode()+b' ';end=b'</'+e.tag.encode()+b'>'
 pat=start+b'[^>]*?BinaryHash="'+e.get('BinaryHash').encode()+b'"[^>]*>'+re.escape(e.text.encode())+end
 def rep(m):
  return m[0].replace(e.get('BinaryHash').encode(),h.encode()).replace(e.text.encode(),base64.b64encode(out))
 data,n=re.subn(pat,rep,data,count=1);assert n==1,e.tag
ar,br=get(E.fromstring(data))
assert all(base64.b64decode(q.text)==base64.b64decode(v.text).replace(field(old),field(new)) for q,v in zip(ar+br,a+b))
(d/'prior.prproj').write_bytes(saved)
(d/'fixed.prproj').write_bytes(gzip.compress(data))
print(len(a),len(b),'caption styles changed')
