from read_caps import *
from lxml import etree as X
root=X.fromstring(gzip.decompress(scancap.p.read_bytes()))
ids={x.get('ObjectID'):x for x in root}; tr,=root.findall('CaptionDataClipTrack');refs=tr.findall('.//TrackItems/TrackItem');T=4233600000
for i in [398,399,400,401,402,403,404,405,460,461]:
 ref=refs[i];item=ids[ref.get('ObjectRef')]; sub=ids[item.find('.//SubClip').get('ObjectRef')];clip=ids[sub.find('Clip').get('ObjectRef')];print(i+1, str(item.findtext('.//Start')),str(item.findtext('.//End')),clip.findtext('.//InPoint'),clip.findtext('.//OutPoint'),caps[i],round((int(a[i][1])-int(a[i][0]))/T),round(60*(width(caps[i])/4.6+.5)))
 if i==401:
  for el in [item,sub,clip,ids[item.find('.//Components').get('ObjectRef')],ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]]:
   print(X.tostring(el,encoding='unicode')[:2500])
for i,p in enumerate(d_full.paragraphs):
 if caps[401] in p.text: print('full paragraph',i,[(r.text[:25],len(r.text)) for r in p.runs])
print('seq num',len(root.findall('Sequence')),[(x.findtext('Name'),x.get('ObjectUID')) for x in root.findall('Sequence')])
for e in root.xpath('//*[text()='+repr(a[-1][1])+']'):print('oldend tag',e.getparent().tag,e.tag)
