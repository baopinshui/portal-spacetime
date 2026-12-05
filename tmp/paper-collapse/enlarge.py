from pathlib import Path
import re
base=Path('tmp/stress21');r=Path('tmp/paper-collapse')
env={};exec((base/'direction.py').read_text(encoding='utf-8-sig').split('ns={};exec(part,ns)')[0],env)
# Enlarge the transparent drawing canvas to the left. Keep the bar and tick marks in place.
legend=env['part'].replace('(2.34,4.05)','(3.54,4.05)').replace('[.14,.07,.12,.68]','[(120+.14*234)/354,.07,.12*234/354,.68]')
center='(120+.20*234)/354'
legend=legend.replace("fig.text(.09,.91,'静能密度',","fig.text("+center+",.91,'2+1d静能密度',ha='center',").replace("fig.text(.09,.79,r","fig.text("+center+",.79,r").replace("fontsize=21,color='white'", "fontsize=21,color='white',ha='center'")
exec(legend,env)
s=(r/'scene.js').read_text(encoding='utf-8')
s=re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+','data:image/png;base64,'+env['b64'],s,count=1)
s=s.replace('drawImage(scaleBar,1576,371)','drawImage(scaleBar,1456,371)').replace('const orbit=ease(737,1150,k);','const orbit=ease(737,1291,k);\n   const phase=Math.max(0,(k-737)/554);\n   const inward=1.08*phase*phase/(phase+.08);')
s=s.replace('5.65+.98*ease(737,972,k)','5.65+5.55*ease(737,866,k)-2.30*travel(866,1360,k,.18)')
s=s.replace('cage:[ease(761,1140,k),ease(737,810,k)]','cage:[inward,ease(737,827,k)]')
s=s.replace('1630-220*ease(875,1140,k),446+18*ease(875,1140,k)','1690-158*inward,432+50*inward')
s=s.replace("   ctx.save();ctx.globalAlpha=ease(1250,1291,k);ctx.fillStyle='#000';ctx.fillRect(0,0,1920,1080);ctx.restore();","")
(r/'scene.js').write_text(s,encoding='utf-8')
p=r/'desk.html';h=p.read_text(encoding='utf-8')
h=h.replace('  vec2 xy=p.xy;','  p=vec3(0.,.175,.08)+2.*(p-vec3(0.,.175,.08));\n  vec2 xy=p.xy;').replace('vec2(.29,.41)','vec2(.145,.205)').replace('(.39+.49*w)','(.48+.31*w)').replace('.33*cageState.x','.20*cageState.x').replace('cageState.x*1.49*w','cageState.x*2.15*w')
p.write_text(h,encoding='utf-8')
p=r/'render.cjs';s=p.read_text(encoding='utf-8-sig').replace("'plate.mp4'","'large-grid.mp4'").replace('[620,737,811,900,995,1140,1249]','[620,737,800,865,950,1070,1200,1291]')
p.write_text(s,encoding='utf-8')
