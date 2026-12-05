from pathlib import Path
from shutil import copyfile
import json

w=Path(__file__).resolve().parent
source=w.parent/'chapter-five-motion-history'
cuts=[65289,65553,65805,66044]
names=['第五节_移除右下提示与双门对称','第五节_构建非惯性门与度规','第五节_待定的度规函数']
length=cuts[-1]-cuts[0]
copyfile(source/'scene.html',w/'scene.html')
render=(source/'render.cjs').read_text('utf8')
render=render.replace('length:703',f'length:{length}').replace("'limitFrame('+i+')'","'limitFrame('+(703+i)+')'")
(w/'render.cjs').write_text(render,'utf8')
enc=(source/'encode.py').read_text('utf8').replace('range(703)',f'range({length})')
p=enc.index('clips =');q=enc.index('\n',p)
clips=[(cuts[i]-cuts[0],cuts[i+1]-cuts[i],s) for i,s in enumerate(names)]
(w/'encode.py').write_text(enc[:p]+'clips = '+repr(clips)+enc[q:],'utf8')
setup=(source/'install.jsx').read_text('utf8')
p=setup.index('var edits=')+len('var edits=');q=setup.index(';',p)
setup=setup[:p]+json.dumps([[cuts[i],cuts[i+1],s+'.mp4'] for i,s in enumerate(names)],ensure_ascii=False)+setup[q:]
for a,b in [(source.name,w.name),('第五节_门侧视与平直外部_右侧大标记','第五节_划去运动历史与加速度提示_右下提示'),
            ('a===64386&&b===64586','a===64998&&b===65289'),('a<65289&&b>64586','a<66044&&b>65289'),
            ('pos/T>=64586&&pos/T<65289?pos:String(64586*T)','pos/T>=65289&&pos/T<66044?pos:String(65289*T)')]:
    assert a in setup
    setup=setup.replace(a,b)
(w/'install.jsx').write_text(setup,'utf8')
samples=[-1,0,10,20,155,263,264,515,516,525,537,754]
proof=(source/'proof.jsx').read_text('utf8').replace(source.name,w.name).replace('64586+','65289+')
p=proof.index('frames=[')+len('frames=');q=proof.index('];',p)+1
(w/'proof.jsx').write_text(proof[:p]+str(samples)+proof[q:],'utf8')
verify=(source/'verify.py').read_text('utf8').replace('chapter-five-flat-exterior','chapter-five-hint-position').replace('pr-729.png','pr-702.png')
verify=verify.replace('cuts=[64586,64785,64998,65289]','cuts='+str(cuts)).replace('[-1,0,43,120,198,199,260,411,451,483,525,561,702]',str(samples))
(w/'verify.py').write_text(verify,'utf8')
