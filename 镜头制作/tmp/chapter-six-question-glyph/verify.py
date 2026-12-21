import gzip
import sys
import xml.etree.ElementTree as E
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from revise import w, start, project, cache, old_cache, checks

shared = w.parent / 'chapter-six-intuition'
sys.path.insert(0, str(shared))
from captions import captions
s = (shared / 'verify.py').read_text('utf8')
exec(s[s.index('def track_rows'):s.index('before=w/')])
before = w / 'before.prproj'
after = project / '传送门.prproj'
assert track_rows(before) == track_rows(after)
assert captions(before) == captions(after)
for k in checks:
    frame = cache / 'program' / f'pr-{start+k}.png'
    expected = cache / 'desk' / f'f{k:04}.jpg'
    delta = abs(rgb(frame)-rgb(expected)).mean()
    assert delta < 4, (k,delta)
    old = np.asarray(Image.open(old_cache / 'desk' / expected.name), dtype=float)
    new = np.asarray(Image.open(expected), dtype=float)
    change = abs(old-new)
    change[620:830,910:1120,:] = 0
    assert change.mean() < .1, (k,change.mean())

def ink(im, threshold, chroma):
    pixels = np.asarray(im.convert('RGB')).astype(int)
    mask = ((pixels.min(2)>threshold) & (pixels.max(2)-pixels.min(2)<chroma)).astype('uint8')
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    ids = np.argsort(stats[1:,-1])[-2:]+1
    mask = np.isin(labels,ids).astype('uint8')
    x,y,width,height = cv2.boundingRect(mask)
    return mask[y:y+height,x:x+width]

frames = cache / 'program'
chapter3 = Image.open(frames/'pr-37240.png').convert('RGB')
chapter6 = Image.open(frames/f'pr-{start+420}.png').convert('RGB')
ref = ink(chapter3.crop((860,365,1070,620)),180,32)
now = ink(chapter6.crop((970,666,1080,806)),235,12)
norm = cv2.resize(ref.astype('float32'),(now.shape[1],now.shape[0]),interpolation=cv2.INTER_AREA) > .5
iou = np.logical_and(norm,now).sum()/np.logical_or(norm,now).sum()
assert iou > .91, (iou,ref.shape,now.shape)
out = Image.new('RGB',(560,266),'#202327')
for i,(im,box,label) in enumerate([(chapter3,(736,300,1184,666),'第三节'),(chapter6,(912,645,1136,828),'第六节')]):
    out.paste(im.crop(box).resize((280,229),Image.Resampling.LANCZOS),(i*280,0))
    draw=ImageDraw.Draw(out)
    draw.text((140+280*i,247),label,fill='white',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18),anchor='mm')
out.save(w/'两处马赛克问号.jpg',quality=96)
print('Verified native Premiere glyphs. White mask IoU:', round(iou,4))
