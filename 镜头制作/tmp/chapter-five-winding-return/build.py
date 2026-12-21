from pathlib import Path
import re

w=Path(__file__).resolve().parent
desk=w.parent/'chapter-five-winding-motion'
focus=w.parent/'chapter-five-winding-focus-a'
title='第五节_分屏退回桌面嵌入全景'
first,end=67871,68123
length=end-first
def replace(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

page=(focus/'scene.html').read_text('utf8')
page=replace(page,'src="field.html"','src="../chapter-five-winding-focus-a/field.html"')
page=replace(page,"const t=Math.max(0,Math.min(1,(k-621)/48)),blend=t*t*t*(10.+t*(-15.+6.*t)),edge=Math.round(960*blend);",
             "const t=Math.max(0,Math.min(1,(k-1562)/48)),blend=1-t*t*t*(10.+t*(-15.+6.*t)),edge=Math.round(960*blend);")
(w/'scene.html').write_text(page,'utf8')
runner=(desk/'render.cjs').read_text('utf8')
runner=replace(runner,'length:1562','length:252')
runner=replace(runner,"'shotFrame('+i+')'","'shotFrame('+(1562+i)+')'")
(w/'render.cjs').write_text(runner,'utf8')
enc=(desk/'encode.py').read_text('utf8').replace('range(1562)','range(252)')
enc=re.sub(r'^clips = .*$', 'clips = '+repr([(0,length,title)]),enc,flags=re.M)
(w/'encode.py').write_text(enc,'utf8')
jsx=(desk/'install.jsx').read_text('utf8').replace(desk.name,w.name)
jsx=re.sub(r'var edits=\[.*?\];',f'var edits=[[{first},{end},"{title}.mp4"]];',jsx)
jsx=replace(jsx,'第五节_二维门嵌入面重现与桌前绕转.mp4','第五节_双门异速与孔道累计缠绕_A门特写.mp4')
jsx=replace(jsx,'a===66044&&b===66309','a===67194&&b===67871')
jsx=replace(jsx,'a<67871&&b>66309','a<68123&&b>67871')
jsx=replace(jsx,'pos/T>=66309&&pos/T<67871?pos:String(66309*T)','pos/T>=67871&&pos/T<68123?pos:String(67919*T)')
(w/'install.jsx').write_text(jsx,'utf8')
proof=(desk/'proof.jsx').read_text('utf8').replace(desk.name,w.name).replace('66309+','67871+')
(w/'proof.jsx').write_text(re.sub(r'frames=\[.*?\]','frames=[-1,0,24,48,251]',proof),'utf8')
verify=(desk/'verify.py').read_text('utf8')
verify=replace(verify,'cuts=(66309,66930,67194,67871)','cuts=(67871,68123)')
verify=replace(verify,'[-1,0,180,647,839,1038,1341,1561]','[-1,0,24,48,251]')
verify=replace(verify,'chapter-five-embedding-front/delivery/f0264.jpg','chapter-five-winding-focus-a/delivery/f1561.jpg')
(w/'verify.py').write_text(verify,'utf8')
