from pathlib import Path
from PIL import Image
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
import numpy as np
p=Path(__file__).resolve().parent
d=r'\mathrm{d}'
eqs={'outside':rf'-c^2{d}t^2+{d}x^2+{d}y^2+{d}z^2',
     'face':rf'-c^2{d}t^2+h^2{d}\theta^2+{d}r^2+r^2{d}\varphi^2',
     'rim':rf'-c^2{d}t^2+h^2{d}\theta^2+b^2{d}\beta^2+(R+b\cos\beta)^2{d}\varphi^2',
     'mark':'\u003f'}
for name,rhs in eqs.items():
 expr=f'${d}s^2={rhs}$'
 r=MathTextParser('agg').parse(expr,dpi=216,prop=FontProperties(size=31,math_fontfamily='stix'))
 mask=Image.fromarray(np.asarray(r.image));im=Image.new('RGBA',mask.size,(255,252,240));im.putalpha(mask)
 im.resize((round(im.width/3),round(im.height/3)),Image.Resampling.LANCZOS).save(p/(name+'.png'))
 print(name,round(im.width/3))
