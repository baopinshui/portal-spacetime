from pathlib import Path
import os
import re

w = Path(__file__).resolve().parent
prev = w.parent / 'chapter-five-winding-motion'
root = w.parent.parent
title = '第五节_双门异速与孔道累计缠绕'
suffix = '_A门特写'

def replace(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old,new)

field = (prev/'field.html').read_text('utf8')
field = replace(field, 'uniform float uTime,uStep,uLookback;', 'uniform float uTime,uStep,uLookback,uLensRise;')
field = replace(field, 'uv.x*uRight+uv.y*uUp', 'uv.x*uRight+(uv.y-uLensRise)*uUp')
field = replace(field, 'const z=15.6,x=.30;', '''
  const progress=Math.min(1,Math.max(0,(k-1114)/72));
  const q=progress**3*(10+progress*(-15+6*progress));
  // The final optical axis is normal to A's stopped face.
  const facing=.90*(14.75+.80-.45-.875)-4*Math.PI, range=12.35;
  const z=15.6+(-.75+range*Math.cos(facing)-15.6)*q;
  const x=.30+(-3.4+range*Math.sin(facing)-.30)*q;
  const yaw=facing*(q+.55*q*(1-q));
  f('uLensRise',.277*q);
  ''')
field = replace(field, "f('uFov',Math.tan(52*Math.PI/360));", '''
  const initial=Math.tan(52*Math.PI/360),final=Math.tan(26.13*Math.PI/360);
  f('uFov',initial*Math.pow(final/initial,q));''')
field = replace(field,"gl.uniform3f(loc('uForward'),0,0,-1);gl.uniform3f(loc('uRight'),1,0,0);",
                "gl.uniform3f(loc('uForward'),-Math.sin(yaw),0,-Math.cos(yaw));gl.uniform3f(loc('uRight'),Math.cos(yaw),0,-Math.sin(yaw));")
field = replace(field,"k/60*55+z","k/60*55+z+q*(range-z)")
(w/'field.html').write_text(field,'utf8')
page = (prev/'scene.html').read_text('utf8').replace('src="desk.html"', 'src="../chapter-five-winding-motion/desk.html"')
(w/'scene.html').write_text(page,'utf8')
runner = (prev/'render.cjs').read_text('utf8').replace('length:1562},(_,i)=>i','length:448},(_,i)=>1114+i')
(w/'render.cjs').write_text(runner,'utf8')
frames = w/'delivery'
frames.mkdir(exist_ok=True)
for k in range(885,1114):
    name=f'f{k:04d}.jpg'
    if not (frames/name).exists():os.link(prev/'delivery'/name,frames/name)
enc=(prev/'encode.py').read_text('utf8').replace('range(1562)','range(885,1562)')
enc=re.sub('^clips = .*$', 'clips = '+repr([(885,677,title+suffix)]),enc,flags=re.M)
(w/'encode.py').write_text(enc,'utf8')
install=(w.parent/'chapter-five-inline-question/install.jsx').read_text('utf8')
install=install.replace('chapter-five-inline-question',w.name).replace('65805, 66044, "第五节_待定的度规函数"',f'67194, 67871, "{title}"')
install=replace(install,"+'_同行问号.mp4'",f"+'{suffix}.mp4'")
install=replace(install,'(pos/T>=65829&&pos/T<66044?pos:String(65829*T))','(pos/T>=67495&&pos/T<67871?pos:String(67495*T))')
(w/'install.jsx').write_text(install,'utf8')
proof=(prev/'proof.jsx').read_text('utf8').replace(prev.name,w.name)
proof=re.sub(r'frames=\[.*?\]','frames=[1113,1114,1150,1186,1341,1561]',proof)
(w/'proof.jsx').write_text(proof,'utf8')
