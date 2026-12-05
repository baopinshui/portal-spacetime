from pathlib import Path
from shutil import copyfile
import json

w=Path(__file__).resolve().parent
source=w.parent/'chapter-five-motion-history'
previous=w.parent/'chapter-five-unknown-function'
relink=w.parent/'chapter-five-mark-placement'
title='第五节_待定的度规函数'
start,end=65805,66044
length=end-start

copyfile(source/'scene.html',w/'scene.html')
r=(source/'render.cjs').read_text('utf8').replace('length:703',f'length:{length}')
r=r.replace("'limitFrame('+i+')'","'limitFrame('+(1219+i)+')'")
(w/'render.cjs').write_text(r,'utf8')
enc=(previous/'encode.py').read_text('utf8')
enc=enc.replace('range(755)',f'range({length})')
a=enc.index('clips =');b=enc.index('\n',a)
enc=enc[:a]+'clips = '+repr([(0,length,title+'_同行问号')])+enc[b:]
(w/'encode.py').write_text(enc,'utf8')
jsx=(relink/'install.jsx').read_text('utf8').replace(relink.name,w.name)
a=jsx.index('var rows=')+len('var rows=');b=jsx.index(',changes=',a)
jsx=jsx[:a]+json.dumps([[start,end,title]],ensure_ascii=False)+jsx[b:]
jsx=jsx.replace('_右侧大标记','_同行问号').replace('UPDATED 2','UPDATED 1')
jsx=jsx.replace('String(64219*T)','(pos/T>=65829&&pos/T<66044?pos:String(65829*T))')
(w/'install.jsx').write_text(jsx,'utf8')
samples=[0,5,12,22,24,160,238]
proof=(previous/'proof.jsx').read_text('utf8').replace(previous.name,w.name).replace('65289+',str(start)+'+')
a=proof.index('frames=[')+len('frames=');b=proof.index('];',a)+1
(w/'proof.jsx').write_text(proof[:a]+str(samples)+proof[b:],'utf8')
verify=(w.parent/'chapter-five-history-type/verify.py').read_text('utf8')
verify=verify.replace('(199,221,300,411,451,483,525,561,702)',str(samples)).replace('(300,483)','(24,)')
(w/'verify.py').write_text(verify,'utf8')
