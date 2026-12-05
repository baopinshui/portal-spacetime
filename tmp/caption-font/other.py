from scancap import *
r=E.fromstring(gzip.decompress(p.read_bytes()));print([(e.tag,(e.text or '')[:120]) for e in r.iter() if 'misans' in (e.text or '').lower()][:30])
a,b=get(r)
for e in b+a[:1]:
 q=base64.b64decode(e.text)
 print(e.tag,q.find(b'MiSansVF'),e.attrib)
