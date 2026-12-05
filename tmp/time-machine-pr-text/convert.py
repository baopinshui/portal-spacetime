from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as X
import base64
d=Path('tmp/time-machine-pr-text')
ns='{http://schemas.microsoft.com/office/2006/xmlPackage}'
xml=X.ElementTree(X.fromstring((d/'word.xml').read_text('utf-16').lstrip(chr(65279)).encode('utf8')))
with ZipFile(d/'latest.docx','w',ZIP_DEFLATED) as z, ZipFile('讲稿_一行一屏.docx') as orig:
 z.writestr('[Content_Types].xml',orig.read('[Content_Types].xml'))
 for part in xml.getroot():
  if part.tag!=ns+'part':continue
  name=part.get(ns+'name')[1:]
  child=part[0]
  z.writestr(name,X.tostring(child[0]) if child.tag==ns+'xmlData' else base64.b64decode(child.text))



