from pathlib import Path
import json,re
w=Path(__file__).resolve().parent;old=w.parent/'chapter-six-desk-frames'
def src(n):return (old/n).read_text('utf-8-sig')
def put(n,s): (w/n).write_text(s,'utf8')
assets=json.loads(src('math.json'))
# Render a vector accent and true roman subscript in the metric's math face.
build=src('build.py')
exec(build[build.index('import re,'):build.index('D=r')].replace("color='#fffaf0'","color='#f4bdde'"))
assets['force']=formula(r'\vec{F}_{\mathrm{in}}',23)
put('math.json',json.dumps(assets))
html=src('desk.html');oldbasis='right=C.unit(cross(forward,[0,0,1]))';assert html.count(oldbasis)==1
put('desk.html',html.replace(oldbasis,'right=C.unit(cross(forward,cam.up||[0,0,1]))'))
shot=src('shot.js').replace('acc=await readImage(assets.acc);','acc=await readImage(assets.acc),force=await readImage(assets.force);')
shot=shot.replace('.60+.57*(s.look[1]-yNeutral),.50],eye=add(center,[.44,-8.35,7.20])','.86+.37*(s.look[1]-yNeutral),.50],eye=add(center,[0,0,10.4])')
shot=shot.replace('rt=unit(cross(fw,[0,0,1]))','rt=unit(cross(fw,[0,1,0]))').replace('target:world(center),fov','target:world(center),up:[-Math.sin(theta),Math.cos(theta),0],fov')
shot=shot.replace('proj([p[0],p[1],.64])','proj([p[0],p[1],1.116])').replace('sg*58','sg*68')
shot=re.sub(r"if\(label==='惯性力'\).*?;\n", """if(label==='force'){
       const x=tip+sg*10-(sg<0?force.width:0);
       ctx.drawImage(force,x,yy-force.height/2);
     }
""",shot)
shot=shot.replace("[-1,'惯性力',forceCol","[-1,'force',forceCol")
shot=re.sub(r"^.*α 为金色方块的固有加速度.*\n",'',shot,flags=re.M)
assert all(x not in shot for x in ['惯性力','固有加速度','-8.35,7.20']) and 'eye=add(center,[0,0,10.4])' in shot
put('shot.js',shot)
put('render.cjs',src('render.cjs').replace("path.join(dir,'outgoing'","path.join(dir,'../chapter-six-desk-frames/outgoing'"))
put('scout.py',src('scout.py'))
oldnames=['第六节_双惯性系互换与脱离跟随','第六节_静止系与加速系的度规']
names=['第六节_俯视双惯性系互换','第六节_俯视静止系与加速系的度规']
s=src('encode.py')
for a,b in zip(oldnames,names):s=s.replace(a,b)
put('encode.py',s)
put('edits.json',json.dumps([[a,b,c+'.mp4',d+'.mp4'] for (a,b),c,d in zip([(79898,80176),(80176,80532)],oldnames,names)],ensure_ascii=False))
put('relink.jsx',(w.parent/'chapter-six-a-still/relink.jsx').read_text('utf-8-sig').replace('chapter-six-a-still','chapter-six-desk-overhead'))
put('proof.jsx',src('proof.jsx').replace('chapter-six-desk-frames','chapter-six-desk-overhead'))
v=src('verify.py')
v=v[:v.index("s=(w.parent/")]+v[v.index("before=w/'before.prproj'"):]
v=v.replace(" rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))"," assert ('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000) in rows")
put('verify.py',v)

