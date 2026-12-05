import gzip
import os
import sys
import xml.etree.ElementTree as E
from pathlib import Path
import numpy as np
from PIL import Image
from prepare import w, old, cache, project, start, cuts, checks

shared = w.parent / 'chapter-six-intuition'
sys.path.insert(0, str(shared))
from captions import captions
source = (shared / 'verify.py').read_text('utf8')
exec(source[source.index('def track_rows'):source.index('before=w/')])
before = w / 'before.prproj'
after = project / '传送门.prproj'
rows = track_rows(after)
tick = 4233600000
for a, b, name in cuts:
    rows.remove(('传送门', 'VideoClipTrack', '0', 'ClipItems', a*tick, b*tick))
assert rows == track_rows(before)
caps = captions(after)
assert caps == captions(before)
assert [(a,b) for a,b,_ in caps if start<=a<cuts[-1][1]] == [(a,b) for a,b,_ in cuts]
prev = Path(os.environ['TEMP']) / 'portal-ch6-paper-offaxis/desk/f0659.jpg'
diffs = []
for k in checks:
    reference = prev if k < 0 else cache / 'desk' / f'f{k:04}.jpg'
    program = cache / 'program' / f'pr-{start+k}.png'
    diff = abs(rgb(reference) - rgb(program)).mean()
    assert diff < 4, (k, diff)
    diffs.append(diff)
join = abs(rgb(cache / 'desk/f0000.jpg') - rgb(prev)).mean()
assert join < .75, join
sheet = Image.new('RGB', (1200, 525))
for i, k in enumerate([100, 215, 420]):
    with Image.open(cache / 'program' / f'pr-{start+k}.png') as frame:
        sheet.paste(frame.crop((570, 104, 1210, 944)).resize((400,525), Image.Resampling.LANCZOS), (400*i,0))
sheet.save(w / '黄门扫过与蓝门问号.jpg', quality=95)
print(len(checks), 'program frames, peak MAE', round(max(diffs),3), 'join',round(join,3),'captions',len(caps))
