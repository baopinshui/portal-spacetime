from pathlib import Path
from shutil import copyfile
import json

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-five-history-type'
source=w.parent/'chapter-five-motion-history'
for name in ('scene.html','render.cjs'):
    copyfile(source/name,w/name)
frames=w/'delivery'
frames.mkdir(exist_ok=True)
for i in range(412,447):
    name=f'f{i:04d}.jpg'
    copyfile(prev/'delivery'/name,frames/name)
enc=(prev/'encode.py').read_text('utf8').replace('range(199,703)','range(412,703)')
enc=enc.replace('in clips[1:]:','in clips[2:]:').replace('_大字暗边.mp4','_右下提示.mp4')
(w/'encode.py').write_text(enc,'utf8')
setup=(prev/'install.jsx').read_text('utf8').replace(prev.name,w.name)
a=setup.index('var rows=')+9
b=setup.index(',changes=',a)
setup=setup[:a]+json.dumps([[64998,65289,'第五节_划去运动历史与加速度提示']],ensure_ascii=False)+setup[b:]
setup=setup.replace("old=File(base+row[2]+'.mp4'),fresh=File(base+row[2]+'_大字暗边.mp4')",
                    "old=File(base+row[2]+'_大字暗边.mp4'),fresh=File(base+row[2]+'_右下提示.mp4')")
setup=setup.replace('pos/T>=64838&&pos/T<65289?pos:String(64886*T)','pos/T>=65147&&pos/T<65289?pos:String(65147*T)').replace('UPDATED 2','UPDATED 1')
(w/'install.jsx').write_text(setup,'utf8')
proof=(prev/'proof.jsx').read_text('utf8').replace(prev.name,w.name)
a=proof.index('frames=[');b=proof.index('];',a)
(w/'proof.jsx').write_text(proof[:a]+'frames=[412,446,462,483,561,702'+proof[b:],'utf8')
verify=(prev/'verify.py').read_text('utf8').replace('(199,221,300,411,451,483,525,561,702)','(412,446,462,483,561,702)').replace('(300,483)','(561,)')
(w/'verify.py').write_text(verify,'utf8')
