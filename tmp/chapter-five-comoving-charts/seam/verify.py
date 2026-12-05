from pathlib import Path
import time
import cv2
import numpy as np
from PIL import Image

here=Path(__file__).resolve().parent
base=here.parents[1]/'chapter-five-markers/verify.py'
ns={'__file__':str(base)}
exec(base.read_text('utf8').split('before=track_info(')[0],ns)
assert ns['track_info'](here/'before.prproj')==ns['track_info'](Path('剪辑/传送门.prproj'))
rows=np.r_[400:430:3,470:684:3]

def check_join(rgb):
    # Every scanline through the middle of the rim is gold across the split.
    r,g,b=rgb[rows,957:963,:].astype(int).transpose(2,0,1)
    rim=(r>140)&(r-b>55)&(g-b>30)
    assert rim.all(), (rows[np.where(~rim)[0]][:4], rgb[540,959,:])

for first,last,title in [(621,925,'第五节_两门坐标对齐_贴合'),(925,1216,'第五节_连接两端坐标系_贴合')]:
    cap=cv2.VideoCapture(str(Path('剪辑/视频')/(title+'.mp4')))
    count=0
    while True:
        ok,im=cap.read()
        if not ok:break
        if first+count>=895:check_join(im[:,:,::-1])
        count+=1
    cap.release()
    assert count==last-first

for k in [621,842,895,924,925,1020,1215]:
    for _ in range(75):
        try:
            with Image.open(here/f'pr-{k}.png') as im: proof=im.convert('RGB')
            break
        except OSError: time.sleep(.2)
    else: raise RuntimeError(f'Premiere frame {k} unavailable')
    if k>=895:check_join(np.asarray(proof))
    def sample(im):return np.asarray(im.crop((0,0,1920,905)).resize((480,226), Image.Resampling.LANCZOS),float)
    with Image.open(here.parent/'delivery'/f'f{k:04d}.jpg') as ref:
        mae=np.abs(sample(ref)-sample(proof)).mean()
    assert mae<4,(k,mae)
    print('PR frame',k,round(mae,2))
print('321 joined frames. Timeline and subtitles unchanged.')
