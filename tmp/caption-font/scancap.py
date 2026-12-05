from pathlib import Path
import xml.etree.ElementTree as E,base64,struct,gzip,sys,re,collections
p=Path('剪辑/传送门.prproj')
sys.path.insert(0,str(p.parent/'字幕切分'))
import prtextstyle_schema_reader as f
def get(root):
 ids={x.get('ObjectID'):x for x in root};uids={x.get('ObjectUID'):x for x in root}
 track=root.find('CaptionDataClipTrack');style=uids[track.find('ParentStyle').get('ObjectURef')];comp=ids[style.find('Component').get('ObjectRef')];param=ids[comp.find('.//Param[@Index="0"]').get('ObjectRef')]
 arr=[]
 for ref in track.findall('.//TrackItems/TrackItem'):
  item=ids[ref.get('ObjectRef')];arr.append(ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData'))
 return arr,[track.find('CaptionDataTemplateStyle'),param.find('StartKeyframeValue')]
if __name__=='__main__':
 r=E.fromstring(gzip.decompress(p.read_bytes()));a,b=get(r)
 print(len(a));raw=base64.b64decode(a[0].text);print(raw.hex(' '));print(f.decode_payload(raw));print([re.findall(b'[ -~]{4,}',base64.b64decode(z.text)) for z in b]);print(collections.Counter(tuple(re.findall(b'[ -~]{5,}',base64.b64decode(z.text))[:2]) for z in a).most_common(12))
