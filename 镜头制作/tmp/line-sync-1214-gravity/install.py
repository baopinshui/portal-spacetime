from pathlib import Path
import os,hashlib,shutil,gzip,sys,json
from lxml import etree as X
w=Path(__file__).resolve().parent
b=w.parents[1]
pr=b/'剪辑/传送门.prproj';doc=b/'讲稿.docx';srt=b/'剪辑/传送门_字幕.srt'
for f in (doc,srt,b/'讲稿_一行一屏.docx'):
    assert f.read_bytes()==(w/('before-'+f.name)).read_bytes(),f
assert hashlib.sha256(pr.read_bytes()).hexdigest()==(w/'stagebase.sha256').read_text()
base=X.fromstring(gzip.decompress(pr.read_bytes()))
new=X.fromstring(gzip.decompress((w/'staged.prproj').read_bytes()))
def index(root):return {n.get('ObjectID'):n for n in root if n.get('ObjectID')}
oldid=index(base);nid=index(new)
def ids_by_index(root):
    return [ref.get('ObjectRef') for ref in root.find('CaptionDataClipTrack').find('.//TrackItems')]
a=ids_by_index(base);z=ids_by_index(new)
assert len(a)==509 and len(z)==530
assert a[:456]==z[:456] and a[456:]==z[477:]
def block(r,i):return r[r[i].find('BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData')
assert [block(oldid,i).text for i in a if i not in (a[452],a[455])]==[block(nid,i).text for i in a if i not in (a[452],a[455])]
assert X.tostring(oldid[a[452]])==X.tostring(nid[a[452]])
allowed={'AudioSequenceSource','VideoSequenceSource','Sequence','CaptionDataClipTrack','CaptionDataClipTrackItem','TranscriptClip',oldid[oldid[a[452]].find('BlockVector/BlockVectorItem').get('ObjectRef')].tag}
assert len(new)==len(base)+21*5
different=[]
for x,y in zip(base,new):
    assert x.tag==y.tag
    if X.tostring(x)!=X.tostring(y):
        different.append(x.tag)
        assert x.tag in allowed, x.tag
from collections import Counter
print('Changed objects',Counter(different))
for t in ('VideoClipTrack','VideoClipTrackItem','AudioClipTrack','AudioClipTrackItem','VideoTransitionTrackItem','AudioTransitionTrackItem'):
    assert [X.tostring(x) for x in base.findall(t)]==[X.tostring(x) for x in new.findall(t)]
print('All picture, sound and transition objects intact. Locked caption item',a[452])
if '--install' in sys.argv:
    targets=[(w/doc.name,doc),(w/srt.name,srt),(w/'staged.prproj',pr)]
    for src,dst in targets:
        tmp=w/('put-'+dst.name)
        shutil.copy2(src,tmp)
        assert tmp.read_bytes()==src.read_bytes()
    for src,dst in targets:
        os.replace(w/('put-'+dst.name),dst)
        assert dst.read_bytes()==src.read_bytes()
    print('Installed.')

