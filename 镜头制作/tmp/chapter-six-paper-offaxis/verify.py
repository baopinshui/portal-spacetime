import base64
import gzip
import sys
import xml.etree.ElementTree as E

import numpy as np
from lxml import etree as X
from PIL import Image

from film import w, project, cuts, checks, proof, out

previous = w.parent / 'chapter-six-intuition'
sys.path.insert(0, str(previous))
sys.path.insert(0, str(w.parent / 'chapter-six-paper-axis-speed'))
from captions_red import allblocks, styles

source = (previous / 'verify.py').read_text('utf8')
exec(source[source.index('def track_rows'):source.index('before=w/')])
before = w / 'before.prproj'
after = project / '传送门.prproj'
assert track_rows(before) == track_rows(after)

def caption_data(path):
    root = X.fromstring(gzip.decompress(path.read_bytes()))
    return {int(item.findtext('.//Start') or 0): base64.b64decode(data.text) for item, data in allblocks(root)}

caps = caption_data(after)
assert len(caps) == 484 and caps == caption_data(before)
red_words = [attributes['fill_color'] for raw in caps.values() if '貌似'.encode() in raw
             for segment, attributes in styles(raw) if segment == '貌似']
assert red_words == [{'r': 255, 'g': 0, 'b': 0}] * 6

start = cuts[0][0]
errors = []
for k in checks:
    frame = proof / f'pr-{start+k}.png'
    delta = abs(rgb(frame) - rgb(out / f'f{k:04d}.jpg')).mean()
    assert delta < 4, (k, delta)
    errors.append(delta)

sheet = Image.new('RGB', (1240, 395))
for i, (k, box) in enumerate([(129, (560, 115, 1180, 510)), (488, (600, 508, 1220, 903))]):
    with Image.open(proof / f'pr-{start+k}.png') as frame:
        sheet.paste(frame.crop(box), (620*i, 0))
sheet.save(w / 'PR偏轴入射与出射.jpg', quality=95)
print('Matched', len(errors), 'Premiere frames. Peak MAE', round(max(errors), 3), 'Red captions', len(red_words))
