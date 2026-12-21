from pathlib import Path
import gzip
import json
import struct
from PIL import Image, ImageDraw, ImageFont

here = Path(__file__).resolve().parent
root = here.parents[1]
scene = json.loads((here.parent / 'chapter-seven-dust-right/scene.json').read_text(encoding='utf8'))
with gzip.open(root / 'examples/material-results/dust_rel_flip.psolid.gz', 'rb') as data:
    assert data.read(8) == b'PSOLID01'
    size, = struct.unpack('<I', data.read(4))
    config = json.loads(data.read(size))['sourceConfig']
geometry = config['geometry']
settings = scene['settings']
assert all(scene['params'][name] == geometry[name] for name in ('R', 'a', 'h'))
assert settings['rayMode'] == 0 and settings['doppler'] and settings['colorShift']
assert settings['lightSpeed'] == config['c'] and config['id'] == 'dust_rel_flip'
assert scene['elasticResult']['asset'] == 'dust_rel_flip.psolid.gz'
radius = geometry['axis_distance']
omega = geometry['center_speed'] / radius

# Coordinates refer to the original 1920 × 1080 picture.
groups = [
    [(0, f"光速：{config['c']:g} m/s"), (0, "相机四速：跟随实际位移"),
     (0, "频移：开"), (0, "光路：零测地线")],
    [(0, f"门对：R={geometry['R']:g} m  a={geometry['a']:g} m  h≈{geometry['h']:.3f} m")],
    [(0, "方块：尘埃")],
    [(0, f"门绕距门心 {radius:g} m 的轴翻转"), (0, f"ω ≈ {omega:.3f} rad/s")],
]
frame = Image.open(here / 'base.png').convert('RGB')
assert frame.size == (1920, 1080)
aa = 4
font = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 14 * aa, index=0)
layer = Image.new('RGBA', (300*aa, 260*aa))
pen = ImageDraw.Draw(layer)
y = 0
for group in groups:
    for indent, line in group:
        pen.text(((3+indent)*aa, (3+y)*aa), line, font=font, fill='white', anchor='lt',
                 stroke_width=5, stroke_fill='black')
        y += 20
    y += 5
patch = layer.resize((300,260), Image.Resampling.LANCZOS)
frame.paste(patch,(13,165),patch)
frame.save(here/'第七节_尘埃翻转_参数样帧.png')
