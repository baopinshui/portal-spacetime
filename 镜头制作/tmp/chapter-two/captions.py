import gzip,sys,base64,xml.etree.ElementTree as E
sys.path.insert(0,'tmp/caption-font');import scancap
r=E.fromstring(gzip.decompress(scancap.p.read_bytes()));ids={a.get('ObjectID'):a for a in r}
for ref,v in zip(r.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem'),scancap.get(r)[0]):
 it=ids[ref.get('ObjectRef')];a,b=[int(it.findtext('.//'+k,'0'))//4233600000 for k in ('Start','End')]
 if 15700<a<17400:print(a,b,scancap.f.decode_payload(base64.b64decode(v.text))[0]['preview_runs'][0]['preview_text'])
