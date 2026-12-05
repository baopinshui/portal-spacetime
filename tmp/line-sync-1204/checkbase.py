from pathlib import Path
import gzip
from lxml import etree as E
d=Path('tmp/line-sync-1204')
active=Path('剪辑/传送门.prproj')
old=(d/('before-'+active.name))
if gzip.decompress(active.read_bytes())!=gzip.decompress(old.read_bytes()):
 a=E.fromstring(gzip.decompress(old.read_bytes()));b=E.fromstring(gzip.decompress(active.read_bytes()))
 for l,r in zip(a,b):
  if E.tostring(l)!=E.tostring(r):print('changed',l.tag,l.get('ObjectID'))
 raise SystemExit(1)
print('Latest project is staged base')
