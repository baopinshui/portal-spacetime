from pathlib import Path
from shutil import copyfile
import json

w=Path(__file__).resolve().parent
source=w.parent/'chapter-five-motion-history'
for name in ('scene.html','render.cjs'):
    copyfile(source/name,w/name)
enc=(source/'encode.py').read_text('utf8').replace('range(703)','range(199,703)')
enc=enc.replace('in clips:', 'in clips[1:]:').replace('(title + ".mp4")','(title + "_大字暗边.mp4")')
(w/'encode.py').write_text(enc,'utf8')
setup=(w.parent/'chapter-five-mark-placement/install.jsx').read_text('utf8')
rows=[[64785,64998,'第五节_外部系中的门运动参数'],[64998,65289,'第五节_划去运动历史与加速度提示']]
start=setup.index('var rows=')+len('var rows=')
end=setup.index(',changes=',start)
setup=setup[:start]+json.dumps(rows,ensure_ascii=False)+setup[end:]
setup=setup.replace('chapter-five-mark-placement',w.name).replace('_右侧大标记','_大字暗边')
setup=setup.replace('String(64219*T)','(pos/T>=64838&&pos/T<65289?pos:String(64886*T))')
(w/'install.jsx').write_text(setup,'utf8')
proof=(source/'proof.jsx').read_text('utf8').replace(source.name,w.name)
start=proof.index('frames=[');end=proof.index('];',start)
(w/'proof.jsx').write_text(proof[:start]+'frames=[199,221,300,411,451,483,525,561,702'+proof[end:],'utf8')
