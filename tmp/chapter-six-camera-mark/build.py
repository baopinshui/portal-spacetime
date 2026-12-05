from pathlib import Path
import json,re,math,shutil,os
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-six-sweep-split';refs=w.parent/'overhead-desk'
def read(n):return (prev/n).read_text('utf-8-sig')
def write(n,s):(w/n).write_text(s,'utf8')
s=read('map.js')
s=s.replace('impact=367,hitAngle=.81,omega=.009,hitR=121;', '''omega=.009,hitR=121;
 // Pull screen vertical back into paper coordinates, including the sheet's tilt.
 const hitAngle=Math.atan2((r[0]-p[0])/U,-(d[0]-p[0])/V);
 const impact=367+(.81-hitAngle)/omega;''')
s=s.replace('hitAngle-omega*(frame-impact)','0.81-omega*(frame-367)')
shape=(refs/'desk.js').read_text('utf-8-sig')
readShape=lambda name:json.loads(re.search(r'const '+name+r'=(\[\[.*?\]\]);',shape)[1].replace('-.','-0.').replace('[.','[0.').replace(',.',',0.'))
outer,inner=readShape('triangle'),readShape('inside')
frag=(refs/'desk.html').read_text('utf8')
assert 'vec4(.98,.93,.78,markerAlpha*.88):vec4(.055,.072,.078,markerAlpha)' in frag
assert 'pixels*110.' in frag
a=s.index(' function triangle(');b=s.index(' ctx.save();ctx.globalAlpha=fade(100,127);',a)
s=s[:a]+''' // Optical centre, screen-space size and mesh from the earlier paper camera.
 const size=110*U/Math.hypot(r[0]-p[0],r[1]-p[1]);
 const outer=OUTER,inner=INNER;
 function triangle(eye,heading){
   const along=unit(heading),side=unit(heading+Math.PI/2);
   function contour(pts){
     pts.forEach(([x,y],j)=>{const v=at(at(eye,along,-size*y),side,size*x);
       if(!j)ctx.moveTo(...v);else ctx.lineTo(...v);});
     ctx.closePath();
   }
   ctx.beginPath();contour(outer);contour(inner);
   ctx.fillStyle='rgb(14,18,20)';ctx.fill('evenodd');
   ctx.beginPath();contour(inner);ctx.fillStyle='rgba(250,237,199,.88)';ctx.fill();
 }
 // Place the projected flight camera direction in the diagram at the stationary eye.
 const yaw=Math.atan2(.145,.974)-Math.atan2(-Math.sin(.40),Math.cos(.40));
 const heading=hitAngle+Math.PI+yaw;
'''.replace('OUTER',json.dumps(outer)).replace('INNER',json.dumps(inner))+s[b:]
s=s.replace('triangle(watch,-.20)','triangle(watch,heading)').replace('triangle(escape,-.20+beta-hitAngle)','triangle(escape,heading+beta-hitAngle)')
s=s.replace('impact+25','impact+55').replace('impact-23','impact-55')
write('map.js',s);raw=read('shot.js')
assert raw.startswith(read('map.js').rstrip())
write('shot.js',s+'\n'+raw[raw.index('async function setupDesk'):])
for n in ('render.cjs','desk.html','math.json','scout.py'):shutil.copy2(prev/n,w/n)
s=read('verify.py').replace(" rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))"," assert ('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000) in rows")
s=s.replace('276,345,361,367,378','260,277,285,296,312,345,367')
write('verify.py',s)
write('relink.jsx',(w.parent/'chapter-six-checkered/relink.jsx').read_text('utf-8-sig').replace('chapter-six-checkered',w.name))
enc=read('encode.py')
edits=[]
for a,b,old,fresh in [(80532,80719,'第六节_A门前等待与纸面分屏','第六节_A门前等待与俯视镜头标记'),(80719,81075,'第六节_纸面演示惯性门扫过与飞出','第六节_门线扫过下方镜头与飞出')]:
 edits.append([a,b,old+'.mp4',fresh+'.mp4']);enc=enc.replace(old,fresh)
write('encode.py',enc);write('edits.json',json.dumps(edits,ensure_ascii=False))
dest=w/'cache/delivery';dest.mkdir(exist_ok=True)
for k in range(100):
 f=dest/f'f{k:04}.jpg'
 if not f.exists():os.link(prev/'cache/delivery'/f.name,f)

