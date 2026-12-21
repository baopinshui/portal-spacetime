import gzip
import json
import sys
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw
from build import w, root, start, show, end, checks, assets

prior = w.parent / 'chapter-six-intuition'
sys.path.insert(0, str(prior))
from captions import captions

src = (prior / 'verify.py').read_text('utf8')
ns = dict(gzip=gzip, E=ET)
exec(src[src.index('def track_rows'):src.index('def rgb(')], ns)
project = root / '剪辑/传送门.prproj'
before = w / 'before.prproj'
rows = ns['track_rows'](project)
for track, a, b in [(0,start,show),(0,show,end),(1,start,start+34),(1,show,end)]:
    rows.remove(('传送门','VideoClipTrack',str(track),'ClipItems',a*4233600000,b*4233600000))
assert rows == ns['track_rows'](before)
cap = captions(project)
assert cap == captions(before)
boundaries = [start,94468,show,94971,95184,95422,95778,96095,end]
assert [(a,b) for a,b,_ in cap if start<=a<end] == list(zip(boundaries,boundaries[1:]))
poses = dict(json.loads((w/'delivery/scene.json').read_text('utf8'))['samples'])
assert abs(poses[0]['a']-.30)<1e-6 and abs(poses[180]['a']-.022)<1e-6
assert all(abs(poses[k]['a']-.30)<1e-6 for k in (290,451,1200,2013))

def program(k):
    return Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB')

def rgb(im):
    return np.asarray(im.convert('RGB').crop((0,0,1920,925)).resize((480,231)), float)

mask = Image.open(root/'剪辑/视频'/assets[3]).convert('RGBA')
overlay = np.asarray(mask,dtype=np.float32)/255
alpha = overlay[:,:,3:]
ink = overlay[:,:,:3]**2.4 * alpha
scores = []
for k in checks:
    im = program(k)
    assert im.size == (1920,1080)
    if k < 0 or 0 < k < 38 or show-start <= k < show-start+20 or k > end-start-25:
        continue
    raw = Image.open(w/'delivery'/f'f{k:04d}.jpg').convert('RGBA')
    if k == 0:
        expected = program(-1)
    elif k < show-start:
        expected = raw
    else:
        # Premiere composites in linear light in this Rec.709 sequence.
        plate = np.asarray(raw.convert('RGB'),dtype=np.float32)/255
        composite = (plate**2.4*(1-alpha)+ink)**(1/2.4)
        expected = Image.fromarray(np.rint(composite*255).astype('uint8'))
        assert np.asarray(im)[9,800,:].min() > 240
    err = abs(rgb(im)-rgb(expected)).mean()
    scores.append((k,round(err,2)))
print('Premiere pixel comparisons:', scores)
assert max(err for _,err in scores) < 5, scores
out = Image.new('RGB',(1280,3*380),'#191c20')
pen = ImageDraw.Draw(out)
for i,k in enumerate((0,106,167,290,600,1840)):
    frame = start+k
    x,y = i%2*640,i//2*380
    out.paste(program(k).resize((640,360),Image.Resampling.LANCZOS),(x,y))
    pen.text((x+8,y+362),f'00:{frame//3600:02}:{frame//60%60:02}:{frame%60:02}',fill='white')
out.save(w/'薄门与两条守恒律实帧.jpg',quality=94)
print('Verified',len(checks),'program exports, 4 new track items, existing edits and captions.')
