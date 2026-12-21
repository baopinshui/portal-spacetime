from pathlib import Path
from shutil import copyfile
import json

w=Path(__file__).resolve().parent
source=w.parent/'chapter-five-motion-history'
prev=w.parent/'chapter-five-unknown-function'
start,end=66044,66309
name='第五节_二维门嵌入面重现与桌前绕转'
frames=[-1,0,12,40,63,100,152,210,264]
scene=(source/'scene.html').read_text('utf8')
anchor='  if(kind!=0 && copyOpacity>0.){'
assert scene.count(anchor)==1
# Reuse the folded mesh and scale it about the aperture, including in the shadow pass.
scene=scene.replace(anchor,'''  if(kind==1 || kind==2 || kind==3){
    vec3 pivot=vec3(0.,(stock.w+1.57079632679*stock.y)*.5,(.09-stock.y+paperLift)*.5);
    world=pivot+1.8*(world-pivot);
  }
'''+anchor)
(w/'scene.html').write_text(scene,'utf8')
r=(source/'render.cjs').read_text('utf8').replace('length:703','length:265').replace("'limitFrame('+i+')'","'limitFrame('+(1458+i)+')'")
(w/'render.cjs').write_text(r,'utf8')
enc=(source/'encode.py').read_text('utf8').replace('range(703)','range(265)')
a=enc.index('clips =');b=enc.index('\n',a)
(w/'encode.py').write_text(enc[:a]+'clips = '+repr([(0,end-start,name)])+enc[b:],'utf8')
jsx=(prev/'install.jsx').read_text('utf8')
a=jsx.index('var edits=')+len('var edits=');b=jsx.index(';',a)
jsx=jsx[:a]+json.dumps([[start,end,name+'.mp4']],ensure_ascii=False)+jsx[b:]
for old,new in [(prev.name,w.name),('第五节_划去运动历史与加速度提示_右下提示','第五节_待定的度规函数_同行问号'),
                ('a===64998&&b===65289','a===65805&&b===66044'),('a<66044&&b>65289','a<66309&&b>66044'),
                ('pos/T>=65289&&pos/T<66044?pos:String(65289*T)','pos/T>=66044&&pos/T<66309?pos:String(66044*T)')]:
    assert old in jsx;jsx=jsx.replace(old,new)
(w/'install.jsx').write_text(jsx,'utf8')
proof=(prev/'proof.jsx').read_text('utf8').replace(prev.name,w.name).replace('65289+','66044+')
a=proof.index('frames=[')+len('frames=');b=proof.index('];',a)+1
(w/'proof.jsx').write_text(proof[:a]+str(frames)+proof[b:],'utf8')
verify=(source/'verify.py').read_text('utf8').replace('chapter-five-flat-exterior','chapter-five-inline-question').replace('pr-729.png','pr-238.png')
verify=verify.replace('cuts=[64586,64785,64998,65289]',f'cuts=[{start},{end}]').replace('[-1,0,43,120,198,199,260,411,451,483,525,561,702]',str(frames))
(w/'verify.py').write_text(verify,'utf8')
