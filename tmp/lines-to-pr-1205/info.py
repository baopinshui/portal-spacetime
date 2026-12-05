from pathlib import Path
import sys,gzip
from lxml import etree as X
w=Path('tmp/lines-to-pr-1205')
sys.path.insert(0,'tmp/line-sync-1204')
from examine import *
xml=X.fromstring(gzip.decompress(project.read_bytes()));ids={e.get('ObjectID'):e for e in xml if e.get('ObjectID')};it=xml.find('CaptionDataClipTrack').find('.//TrackItems');ref=list(it)[283];item=ids[ref.get('ObjectRef')]
print(X.tostring(item,encoding='unicode')[:2400]);fd=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData');print(fd.attrib)
for tag in ['AudioSequenceSource','VideoSequenceSource','Sequence']:
 for n in xml.findall(tag):print(tag,[(e.tag,e.text) for e in n.iter() if e.text and e.text.isdigit() and int(e.text)==ends[-1]*T])
