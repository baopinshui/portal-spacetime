from pathlib import Path
import gzip
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

p=Path('tmp/rim-readable')
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
assert get(p/'before.prproj')==get(scancap.p)
print('Caption text and timing unchanged:',len(get(scancap.p)))

def audio(path):
    root=ET.fromstring(gzip.decompress(path.read_bytes()))
    ids={e.get('ObjectID'):e for e in root if e.get('ObjectID')}
    def canonical(e, seen=()):
        # Premiere renumbers object references when media is imported.
        attrs={k:v for k,v in e.attrib.items() if k not in ('ObjectID','ObjectRef')}
        ref=e.get('ObjectRef')
        linked=canonical(ids[ref],seen+(ref,)) if ref in ids and ref not in seen else None
        return e.tag,attrs,(e.text or '').strip(),[canonical(c,seen) for c in e],linked
    return [canonical(e) for e in root if e.tag=='AudioClipTrack']
assert audio(p/'before.prproj')==audio(scancap.p)
print('Audio clip tracks unchanged')

frames=[31120,31132,31144,31227,31426,31427]
sheet=Image.new('RGB',(1280,1080))
for j,k in enumerate(frames):
    im=Image.open(p/f'final{k}.png').convert('RGB')
    sheet.paste(im.resize((640,360),Image.Resampling.LANCZOS),(j%2*640,j//2*360))
sheet.save(p/'review.jpg',quality=94)
print('PR review:',p/'review.jpg')

left=np.array(Image.open(p/'final31426.png').convert('RGB'))
right=np.array(Image.open(p/'final31427.png').convert('RGB'))
print('Cut equation mean pixel delta:',np.abs(left[:255,:430].astype(float)-right[:255,:430]).mean())


