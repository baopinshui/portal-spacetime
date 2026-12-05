from pathlib import Path
import cv2,numpy as np,sys,gzip,xml.etree.ElementTree as ET
r=Path('tmp/stress21');out=Path('剪辑/视频/第一节_门面与门框能动张量_静能色标.mp4')
def frame(p,k):
 c=cv2.VideoCapture(str(p));c.set(cv2.CAP_PROP_POS_FRAMES,k);ok,f=c.read();c.release();assert ok
 return f
c=cv2.VideoCapture(str(out));assert tuple(round(c.get(i)) for i in (3,4,5,7))==(1920,1080,60,1067);c.release()
prev=frame(next(out.parent.glob('*三速测地线_放缓.mp4')),540)
start=frame(out,0);tail=frame(out,1066)
print('join luma avg',round(float(np.abs(prev.astype(float)-start).mean()),2),'last frame max',tail.max())
assert np.abs(prev.astype(float)-start).mean()<1.8 and tail.max()<8
still=frame(out,645)
cv2.imwrite(str(r/'final-PR-source.jpg'),cv2.resize(still,(960,540),interpolation=cv2.INTER_AREA))
# Check the complete caption track against the saved working copy without comparing PR's volatile IDs.
sys.path.insert(0,'tmp/caption-font');import scancap
def caps(path):
 root=ET.fromstring(gzip.decompress(path.read_bytes()))
 blocks=scancap.get(root)[0];ids={v.get('ObjectID'):v for v in root}
 refs=root.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem')
 return [(item.findtext('.//Start'),item.findtext('.//End'),value.text) for ref,value in zip(refs,blocks) for item in [ids[ref.get('ObjectRef')]]]
assert caps(r/'before-edit.prproj')==caps(scancap.p)
print('verified captions',len(caps(scancap.p)))
