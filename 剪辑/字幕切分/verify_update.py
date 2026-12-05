from pathlib import Path
import gzip
p=Path(r'D:\传送门\剪辑\传送门.prproj');b=gzip.decompress(p.read_bytes());assert b.startswith(b"<?xml version='1.0' encoding='utf8'?>");p.write_bytes(gzip.compress(b.replace(b"encoding='utf8'",b"encoding='utf-8'",1)))
s=Path(r'D:\传送门\剪辑\字幕切分\update_current.py');t=s.read_text(encoding='utf-8-sig').replace("encoding='utf8',xml_declaration=True","encoding='utf-8',xml_declaration=True");s.write_text(t,encoding='utf8')
# Execute read-only validation section with the required input variables.
import xml.etree.ElementTree as E,base64,struct,json
O=p.parent;project=p;FRAME=4233600000;timing=json.loads((O/'字幕切分'/'字幕时间表.json').read_text(encoding='utf8'));lines=[c['text'] for c in timing]
r=E.fromstring(gzip.decompress(p.read_bytes()));raw=base64.b64decode(r.find('Block').findtext('FormattedTextData')) if r.find('Block') is not None else None
ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')};item=ids[r.find('CaptionDataClipTrack').find('.//TrackItems/TrackItem').get('ObjectRef')];raw=base64.b64decode(ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].findtext('FormattedTextData'))
checks=t[t.index("r=E.fromstring(gzip.decompress(project.read_bytes()));ids=",t.index("p=O/'字幕生成说明.txt'")):t.index("print(json.dumps(dict(screens=")];exec(checks)
from docx import Document
import re
assert re.sub(r'（[^（）]*）|\([^()]*\)','',''.join(p.text for p in Document(O.parent/'讲稿.docx').paragraphs))==''.join(lines)
print('VALIDATED',len(lines),'screens',timing[-1]['end_frame'],'frames',max(c['width'] for c in timing),'max width')
print((O/'字幕生成说明.txt').read_text(encoding='utf8'))
