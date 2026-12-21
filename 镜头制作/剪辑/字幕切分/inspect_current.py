from pathlib import Path
import gzip,xml.etree.ElementTree as E,base64,struct
r=E.fromstring(gzip.decompress(Path(r'D:\传送门\剪辑\传送门.prproj').read_bytes())); ids={e.get('ObjectID'):e for e in r}
tr=r.find('CaptionDataClipTrack'); refs=tr.findall('.//TrackItems/TrackItem'); item=ids[refs[0].get('ObjectRef')]
for e in [tr,item,ids[item.find('.//SubClip').get('ObjectRef')]]: print(E.tostring(e,encoding='unicode'))
block=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')];b=base64.b64decode(block.findtext('FormattedTextData'));print('BLOB',len(b),struct.unpack_from('<I',b,400)[0],b[404:])
print('COUNTS',len(refs),[(t.tag,len(t.findall('.//TrackItems/TrackItem'))) for t in r.findall('VideoClipTrack')+r.findall('AudioClipTrack')]);print('FPS',[(e.tag,e.findtext('.//FrameRate')) for e in r if 'TrackGroup' in e.tag])
