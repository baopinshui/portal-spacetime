from pathlib import Path
import gzip
import json
import struct
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'film-parameter-overlay'))
from make import line_image, ff

root = here.parents[1]
scene = json.loads((root/'视频输出/新度规高精度/00_rel_center_overview.scene.json').read_text('utf8'))
with gzip.open(root/'examples/extended-results/rel_center.psolid.gz','rb') as f:
    size = struct.unpack_from('<I',f.read(12),8)[0]
    meta = json.loads(f.read(size))
law = meta['sourceConfig']['parameters']['params']
geo = meta['geometry']
assert meta['kind']=='FEM' and geo['motion']=='orbit' and meta['offset']==0
assert scene['settings']['rayMix']==0 and scene['settings']['doppler'] and scene['settings']['colorShift']
groups=[
    [f"光速：{meta['c']:g} m/s",'相机四速：视作静态观者','频移：开','光路：零测地线'],
    [f"门对：R={scene['params']['R']:g} m",f"a={meta['a']:g} m  h≈{meta['h']:.3f} m"],
    ['方块：连续介质',f"剪切模量 μ：{law['mu']:g} ρ₀c²",f"弛豫支路模量 μᵥ：{law['muv']:g} ρ₀c²",f"弛豫时间 τ：{law['relax']:g} s"],
    [f"B 门绕距门心 {geo['radius']:g} m 的轴翻转",f"ω ≈ {geo['omega']:.3f} rad/s"]
]
overlay=Image.new('RGBA',(1920,1080))
y=165
for group in groups:
    for text in group:
        overlay.alpha_composite(line_image(text,(255,255,255)),(13,y))
        y+=32
    y+=8
# Fit the stress legend above the parameter stack using the same left margin
# as the preceding stress/strain legends in this chapter.
overlay.alpha_composite(line_image('等效应力 / (ρ₀c²)',(255,255,255)),(45,23))
draw=ImageDraw.Draw(overlay)
x,y,w=49,64,243
draw.rectangle((x-1,y-1,x+w,y+14),fill='white',outline='black',width=1)
for i in range(w):
    s=i/(w-1)
    rgb=np.clip(1.5-np.abs(4*s-np.array([3,2,1])),0,1)
    draw.line((x+i,y,x+i,y+11),fill=tuple(np.rint(255*rgb).astype(int)))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
for t in (0,.5,1):
    value=t*meta['maxStress']
    draw.text((x+t*(w-1),y+14),f'{value:.4f}' if t else '0',fill='white',stroke_width=2,stroke_fill='black',font=font,anchor='mt')
if __name__ == '__main__':
    overlay.save(here/'params.png')
    # One image and a timed alpha ramp keep this an independently editable PR layer.
    dest = here/'第七节_介质正中翻转_场景参数与应力色标.mov'
    subprocess.run([str(ff),'-y','-v','error','-loop','1','-framerate','60','-i',str(here/'params.png'),
                    '-vf','format=rgba,fade=t=in:s=12:n=22:alpha=1,setsar=1',
                    '-frames:v','300','-c:v','qtrle','-pix_fmt','argb','-threads','2',str(dest)],check=True)
