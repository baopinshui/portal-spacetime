from base64 import b64encode
from math import radians, tan
from pathlib import Path
from io import BytesIO
import json
import numpy as np
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
from PIL import Image

w = Path(__file__).resolve().parent
prior = w.parent / 'chapter-five-fold-copies'
page = (prior/'scene.html').read_text('utf8')

def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)

page = once(page,"return output.toDataURL('image/jpeg',.975).split(',')[1];",'return output;')
rig = (w.parent/'chapter-five-desk-split/frame.js').read_text('utf8')
setup = (w.parent/'hyper-gate/hyper.js').read_text('utf8').split(' const az0=')[0]
rig = once(rig,'/* ORIGINAL_EMBEDDING_GATE */',setup)
rig = rig.replace('out.width=960','out.width=1920').replace('Wout=960','Wout=1920')
rig = rig.replace('2.8239129',format(1/tan(radians(37/2)),'.12f')).replace('fov:39','fov:37')
a=rig.index('  const height=')
b=rig.index('  function project',a)
rig=rig[:a]+'''  const radius=1.13,deskTop=deskZ+.026*scale;
  const focal=Hout*.5/Math.tan(18.5*rad);
  let eye,target,f,right,up;
'''+rig[b:]
a=rig.index('  return k=>{')
b=rig.index('    const axes=',a)
rig=rig[:a]+'''  return (centers,yaw,e,g)=>{
    eye=e;target=g;
    f=unit(sub(world(target),world(eye)));right=unit([f[1],-f[0],0]);
    up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
    window.paperCopies=[];
'''+rig[b:]
rig=once(rig,"return out.toDataURL('image/jpeg',.975).split(',')[1];",'''const c=world(centers[1]);
    const point=(u,v)=>project(add(c,add(mul(axes[1],radius*u),mul(Z,radius*v))));
    const facing=dot(axes[1],right), u=.60*facing;
    return {canvas:out,face:point(-.18*facing,.10),rim:point(u,Math.sqrt(1-u*u))};''')

def sprite(formula, size=43):
    parsed=MathTextParser('agg').parse('$'+formula+'$',dpi=216,prop=FontProperties(size=size,math_fontfamily='stix'))
    mask=Image.fromarray(np.asarray(parsed.image))
    im=Image.new('RGBA',mask.size,(250,249,244));im.putalpha(mask)
    buf=BytesIO()
    im.resize((round(im.width/3),round(im.height/3)),Image.Resampling.LANCZOS).save(buf,format='PNG')
    return {'src':'data:image/png;base64,'+b64encode(buf.getvalue()).decode(),
            'ascent':(mask.height-parsed.depth)/3}

d=r'\mathrm{d}'
sprites=[sprite(d+'s^2='),sprite('???'),
         sprite(rf'-c^2{d}t^2+h^2{d}\theta^2+{d}r^2+r^2{d}\varphi^2'),
         sprite(rf'-c^2{d}t^2+h^2{d}\theta^2+b^2{d}\beta^2'),
         sprite(rf'+(R+b\cos\beta)^2{d}\varphi^2'),sprite(r'b=a-h\cos\theta',33)]
shot=(w/'shot.js').read_text('utf8').replace('/* ORIGINAL_MATH */',json.dumps(sprites))
(w/'scene.html').write_text(once(page,'</body></html>','<script>'+rig+'</script><script>'+shot+'</script></body></html>'),'utf8')
