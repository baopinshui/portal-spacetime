from read_caps import *
from lxml import etree as X
r=X.fromstring(gzip.decompress(scancap.p.read_bytes()))
for x in r.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 print(x.tag,x.findtext('OriginalDuration'),[e.attrib for e in x.findall('.//Sequence')])
print([(t.tag,t.text) for t in r.find('Sequence').findall('./Node/Properties/*') if 'Out' in t.tag])
print('track data',[(x.tag,len(x.findall('.//TrackItems/TrackItem'))) for x in r if 'ClipTrack' in x.tag and not x.tag.endswith('Item')][:35])
