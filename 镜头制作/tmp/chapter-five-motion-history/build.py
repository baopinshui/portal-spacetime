from base64 import b64encode
from io import BytesIO
from pathlib import Path
import json
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser
from PIL import Image, ImageFilter, ImageOps

w=Path(__file__).resolve().parent
grid=w.parent/'chapter-five-grid-orbit'
prev=w.parent/'chapter-five-flat-exterior'
parser=MathTextParser('agg')
def sprite(expr,size,outline=False):
    p=parser.parse('$'+expr+'$',dpi=216,prop=FontProperties(size=size,math_fontfamily='stix'))
    alpha=Image.fromarray(np.asarray(p.image))
    img=Image.new('RGBA',alpha.size,(250,249,244))
    img.putalpha(alpha)
    ascent=alpha.height-p.depth
    if outline:
        img=ImageOps.expand(img,border=6)
        edge=Image.new('RGBA',img.size)
        edge.putalpha(img.getchannel('A').filter(ImageFilter.MaxFilter(13)))
        edge.alpha_composite(img);img=edge;ascent+=6
    buf=BytesIO()
    img.save(buf,format='PNG')
    width,height=(round(d/3) for d in img.size)
    return {'src':'data:image/png;base64,'+b64encode(buf.getvalue()).decode(),
            'width':width,'height':height,'ascent':ascent/3}

expr={'metric':r'g_{\mu\nu}','func':r'=f(','pose':r'\mathbf{X},\,R','vel':r'\mathbf{v}',
      'spin':r'\boldsymbol{\omega}','history':r'\mathcal{H}_{<t}','comma':',','close':')','acc':r'\mathbf{a}','omegaDot':r'\dot{\boldsymbol{\omega}}',
      'unknown':r'=\mathrm{???}'}
sprites={k:sprite(v,42 if k=='omegaDot' else 68,k=='omegaDot') for k,v in expr.items()}
base=(grid/'scene.html').read_text('utf8').split('</script><script>window.limitFrame=')[0]+'</script>'
shot=(w/'shot.js').read_text('utf8').replace('/* MATH_SPRITES */',json.dumps(sprites))
(w/'scene.html').write_text(base+'<script>'+shot+'</script></body></html>','utf8')

cuts=[64586,64785,64998,65289]
names=['第五节_双门翻转与简谐平移','第五节_外部系中的门运动参数','第五节_划去运动历史与加速度提示']
n=cuts[-1]-cuts[0]
r=(prev/'render.cjs').read_text('utf8').replace("await ev('window.deskMarkReady.then(()=>true)');",'').replace('length:730','length:'+str(n))
(w/'render.cjs').write_text(r,'utf8')
enc=(prev/'encode.py').read_text('utf8').replace('range(730)',f'range({n})')
rows=[(cuts[i]-cuts[0],cuts[i+1]-cuts[i],name) for i,name in enumerate(names)]
start=enc.index('clips =');end=enc.index('\n',start)
(w/'encode.py').write_text(enc[:start]+'clips = '+repr(rows)+enc[end:],'utf8')

setup=(prev/'install.jsx').read_text('utf8')
start=setup.index('    var edits=');end=setup.index('    if(!p',start)
setup=setup[:start]+'    var edits='+json.dumps([[cuts[i],cuts[i+1],name+'.mp4'] for i,name in enumerate(names)],ensure_ascii=False)+';\n'+setup[end:]
for a,b in [(prev.name,w.name),('第五节_纸面认同与非惯性门横向压强','第五节_门侧视与平直外部_右侧大标记'),
          ('a===62445&&b===63856','a===64386&&b===64586'),('a<64586&&b>63856','a<65289&&b>64586'),
          ('pos/T>=63856&&pos/T<64586?pos:String(63856*T)','pos/T>=64586&&pos/T<65289?pos:String(64586*T)')]:
    assert a in setup
    setup=setup.replace(a,b)
(w/'install.jsx').write_text(setup,'utf8')
proof=(prev/'proof.jsx').read_text('utf8').replace(prev.name,w.name).replace('63856+','64586+')
a=proof.index('frames=[');b=proof.index('];',a)
proof=proof[:a]+'frames=[-1,0,43,120,198,199,260,411,451,483,525,561,702'+proof[b:]
(w/'proof.jsx').write_text(proof,'utf8')
