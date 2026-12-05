from pathlib import Path
import json,re,shutil
w=Path(__file__).resolve().parent;old=w.parent/'chapter-six-free-stop';desk=w.parent/'chapter-six-camera-mark'
def read(p):return p.read_text('utf-8-sig')
def put(n,s):(w/n).write_text(s,'utf8')
s=read(old/'shot.js').replace('const f=[.974,-.17,.145];','''const axisTarget=cfg.mouths[0].center;
  const aim=sub(axisTarget,eye), f=mul(aim,1/Math.hypot(...aim));''').replace('k<=1072','k<=1396').replace('last:path[1071]','axisTarget,initial:path[0],last:path[1395]')
put('native.js',s)
html=read(old/'scene.html');a=html.index('(()=>{window.beginWait=');b=html.index('syncParameters();syncCameraUI();initialize();',a)
cfg=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
put('scene.html',html[:a]+'(()=>{'+s.replace('SCENE',json.dumps({n:cfg[n] for n in ('params','mouths','objects')},ensure_ascii=False))+'})();\n'+html[b:])
r=read(old/'render.cjs').replace('range(462,1072)','range(0,1396)')
put('render.cjs',r)
s=read(desk/'shot.js')
a=s.index(' const yaw=Math.atan2(.145,');b=s.index(' ctx.save();ctx.globalAlpha=fade',a)
s=s[:a]+''' // In plan view the camera looks radially inward, directly toward the A axis.
 const heading=hitAngle+Math.PI;
'''+s[b:]
a=s.index('   const edge=Math.round(960*ease(j,0,71));');b=s.index("   return film.toDataURL",a)
s=s[:a]+s[b:].replace("return film.toDataURL","return desk.toDataURL",1)
put('shot.js',s)
for n in ['desk.html','math.json']:shutil.copy2(desk/n,w/n)
r=read(desk/'render.cjs').replace("scout?'scout':'delivery'","scout?'desk-scout':'desk'").replace('length:543','length:534').replace("const bg=fs.readFileSync(path.join(dir,'cache','left','f'+String(k).padStart(4,'0')+'.jpg')).toString('base64');","const bg=null;")
put('desk.cjs',r)
cuts=[(0,187,'第六节_轴线机位_A门前等待'),(187,543,'第六节_轴线机位_由分屏展开'),(543,782,'第六节_轴线机位_受门扫入'),(782,1072,'第六节_轴线机位_门内减速'),(1072,1396,'第六节_轴线机位_继续自由飞行')]
enc=read(old/'encode.py')
oldcuts=eval(re.search(r'^cuts=(.*)$',enc,re.M)[1])
put('encode.py',re.sub(r'^cuts=.*$',f'cuts={cuts!r}',enc,flags=re.M))
put('edits.json',json.dumps([[80532+a,80532+b,orig[2]+'.mp4',n+'.mp4'] for (a,b,n),orig in zip(cuts,oldcuts)],ensure_ascii=False))
put('relink.jsx',read(old/'relink.jsx').replace(old.name,w.name))
s=read(old/'append.jsx').replace(old.name,w.name).replace(oldcuts[1][2],cuts[3][2]).replace('a===80719&&b===81075','a===81314&&b===81604').replace('a<81604&&b>81075','a<81928&&b>81604')
put('append.jsx',re.sub('var edits=.*?;', 'var edits='+json.dumps([[81604,81928,cuts[-1][2]+'.mp4']],ensure_ascii=False)+';',s))
