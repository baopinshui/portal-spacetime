from read_caps import *
from lxml import etree as X
from fractions import Fraction
r=X.fromstring(gzip.decompress(scancap.p.read_bytes()))
ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')}; items=r.find('CaptionDataClipTrack').find('.//TrackItems')
for i in [97,98,99,100,101]:
 ref=items[i];item=ids[ref.get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')];group=[item,ids[item.find('.//Components').get('ObjectRef')],sub,ids[sub.find('Clip').get('ObjectRef')],ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]]
 print(i,[(el.tag,len(r.xpath('//*[@ObjectRef=$id]',id=el.get('ObjectID')))) for el in group],ref.attrib)
print('videoduration',[(e.tag,e.text) for e in r.xpath('//*[text()=$t]',t=a[-1][1])][:22])
for p in d_full.paragraphs[8:10]:
 print('runs',[(len(run.text),run.text[:15]) for run in p.runs])
for j in [95,96,97,98,99,100,101,102,107,200,400,468]:print(j,int(a[j][0])/4233600000)
t=Fraction(0);opts=[Fraction(i,46) for i in range(-23,23)]
for j in range(97,len(a)):
 t+=Fraction(int(width(caps[j])*2)*150,23)+30;good=[v for v in opts if int(a[97][0])//4233600000+int(t+v+Fraction(1,2))==int(a[j][1])//4233600000]
 if not good:print('drift at',j);break
 opts=good
print('valid phase',opts)
