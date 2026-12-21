from examine import *
from lxml import etree
import gzip
root=X.fromstring(gzip.decompress(project.read_bytes()))
print('seq', [(x.findtext('Name'),x.get('ObjectUID')) for x in root.findall('Sequence')])
print('caption track count',len(root.findall('CaptionDataClipTrack')))
ids={x.get('ObjectID'):x for x in root}
items=root.find('CaptionDataClipTrack').find('.//TrackItems'); refs=sorted(items,key=lambda x:int(ids[x.get('ObjectRef')].findtext('.//Start')))
item=ids[refs[257].get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')];clip=ids[sub.find('Clip').get('ObjectRef')]
print(X.tostring(item,encoding='unicode')[:2700]);print(X.tostring(clip,encoding='unicode')[:1300])
print('lastdur',ends[-1],[(x.tag,x.findtext('OriginalDuration')) for x in root.xpath('./AudioSequenceSource|./VideoSequenceSource') if x.find('.//Sequence') is not None])
print('check',source,project,lines[254:261])
