from pathlib import Path
import re,json
w=Path(__file__).resolve().parent
prev=w.parent/'chapter-five-dirac-gates'
wind=w.parent/'chapter-five-winding-motion'
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
# Both constructions share the lamp shadow maps, the depth buffer and the desk shader.
s=(w.parent/'chapter-five-dirac-belt/desk.html').read_text('utf8').split('</script><script>function windAngles')[0]+'</script>'
s=replace(s,"const mode=window.shotSubject||'paper',spin=window.shotSpin||0;","const compare=!!window.showPaper,spin=window.shotSpin||0;")
s=replace(s,"if(mode==='belt' && spin!==beltAngle)","if(compare && spin!==beltAngle)")
s=replace(s,"[mode,mode==='belt'?spin:0,","[compare,compare?spin:0,")
s=replace(s,'if(mode==="paper"){solid();veil();}else if(mode==="belt")drawBelt();','if(compare){solid();drawBelt();veil();}')
s=replace(s,'if(mode==="belt")drawBelt();','if(compare)drawBelt();')
s=replace(s,'if(mode==="paper"){solid();','if(compare){solid();')
s=replace(s,'const size=1.42,half=.56,cubeZ=2.70','const size=1.05,half=.56,cubeZ=2.70')
s=replace(s,'origin=[1.13,-.24,foot]','origin=[4.64,1.51,foot]')
# Move the existing embedding in 3D around its throat centre, preserving contact with the mat.
import math
scale=4.05/3.6
c,sn=.08/math.hypot(.08,1.13),-1.13/math.hypot(.08,1.13)
cy=2.32+math.pi*.45/2
wx,wy=scale*(c*.11-sn*(-2.21)),cy+scale*(sn*.11+c*(-2.21))
plane=-.45-.032+.026*scale
s=replace(s,'world=pivot+1.8*(world-pivot);',f'world=pivot+1.8*(world-pivot);\n    world=vec3({wx:.9f},{wy:.9f},{plane:.9f})+.64*(world-vec3(0.,{cy*.5:.9f},{plane:.9f}));')
(w/'scene.html').write_text(s+'<script>'+ (w/'shot.js').read_text('utf-8-sig')+'</script></body></html>','utf8')
cuts=[69855,70055,70385,70780,71188]
titles=['第五节_桌面推入与两种嵌入构造打叉','第五节_周期双门与问号','第五节_双门周期运动与绕转','第五节_抛开嵌入与双门持续运动']
length=cuts[-1]-cuts[0]; scout=[-1,0,24,52,135,199,236,285,458,529,560,930,1269,1332]
r=(wind/'render.cjs').read_text('utf8').replace('length:1562',f'length:{length}')
(w/'render.cjs').write_text(r,'utf8')
(w/'opening.cjs').write_text(r.replace("out=path.join(dir,'delivery')","out=path.join(dir,'opening')").replace('length:1333','length:242'),'utf8')
s=(wind/'encode.py').read_text('utf8').replace('range(1562)',f'range({length})')
s=re.sub(r'^clips = .*$', 'clips = '+repr([(a-cuts[0],b-a,n) for a,b,n in zip(cuts,cuts[1:],titles)]),s,flags=re.M)
s=s.replace('for first, length, title in clips:',"import sys\nfor first, length, title in (clips[:2] if '--opening' in sys.argv else clips[2:]):")
(w/'encode.py').write_text(s,'utf8')
s=(prev/'install.jsx').read_text('utf8').replace(prev.name,w.name)
s=replace(s,'第五节_狄拉克纽带与方块两圈复原.mp4','第五节_双门平视与四圈解缠绕.mp4')
s=replace(s,'a===68123&&b===68822','a===69048&&b===69855')
s=replace(s,'a<69855&&b>68822','a<71188&&b>69855')
s=replace(s,'pos/T>=68822&&pos/T<69855?pos:String(68915*T)','pos/T>=69855&&pos/T<71188?pos:String(69855*T)')
s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps([[a,b,n+'.mp4'] for a,b,n in zip(cuts,cuts[1:],titles)],ensure_ascii=False)+';',s)
(w/'install.jsx').write_text(s,'utf8')
s=(prev/'proof.jsx').read_text('utf8').replace(prev.name,w.name).replace('68822+','69855+')
(w/'proof.jsx').write_text(re.sub(r'frames=\[.*?\]','frames='+str(scout),s),'utf8')
s=(prev/'verify.py').read_text('utf8').replace('cuts=(68822,69048,69855)','cuts='+repr(cuts))
s=s.replace('[-1,0,48,130,198,225,226,325,432,624,835,1032]',str(scout)).replace('chapter-five-dirac-belt/delivery/f0950.jpg',prev.name+'/delivery/f1032.jpg')
(w/'verify.py').write_text(s,'utf8')
