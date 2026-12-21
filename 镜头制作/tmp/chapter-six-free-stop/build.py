from pathlib import Path
import json,re,shutil
w=Path(__file__).resolve().parent;old=w.parent/'chapter-six-sweep-split';prev=w.parent/'chapter-six-camera-mark'
def read(p):return p.read_text('utf-8-sig')
def put(n,s):(w/n).write_text(s,'utf8')
s=read(old/'left.js').replace('const height=Math.round(width*1080/960)','const height=Math.round(width*1080/1920)')
a=s.index('  const path=[];');b=s.index('  const film=',a)
s=s[:a]+'''  const clamp=t=>Math.max(0,Math.min(1,t));
  const ease=(k,a,b)=>{const u=clamp((k-a)/(b-a));return u**3*(10+u*(-15+6*u));};
  const area=(k,a,b)=>{const u=clamp((k-a)/(b-a));return (b-a)*(u**6-3*u**5+2.5*u**4)+Math.max(k-b,0);};
  const tau=k=>(k+1.4*(area(k,600,752)-area(k,810,941)))/60;
  const path=[];
  for(let k=0;k<=1072;k++){
    if(k)camera.update(tau(k)-tau(k-1),{thrust:[0,0,0]});
    if(camera.frozen)throw Error(camera.lastError+' at '+k);
    path.push({state:structuredClone(camera.state),T:camera.coordinateTime,tau:camera.properTime,U:camera.U.slice(),E:camera.E.map(e=>e.slice())});
  }
  const speed=k=>Math.hypot(...sub(path[k+1].state.q,path[k].state.q))/(path[k+1].T-path[k].T);
  const entry=path.findIndex(p=>p.state.chart!==0);
  const ratio=speed(941)/speed(entry+1);
  if(entry!==560||ratio>.020)throw Error('Trajectory mismatch '+[entry,ratio]);
'''+s[b:]
s=s.replace('camera.properTime=k/60;', '''camera.properTime=p.tau;
    const spread=ease(k,462,534),focal=480/Math.tan(103*Math.PI/360);
    // Keep the old half-frame exactly at the join, then progressively widen the lens coverage.
    const focalEnd=960/Math.tan(122*Math.PI/360);
    settings.fov=360/Math.PI*Math.atan(960/(focal+(focalEnd-focal)*spread));''')
s=s.replace('last:path[542],','entry,ratio,entrySpeed:speed(entry+1),targetSpeed:speed(941),target:path[941],last:path[1071],')
put('shot.js',s)
base=read(old/'scene.html');a=base.index('(()=>{window.beginWait=');b=base.index('syncParameters();syncCameraUI();initialize();',a)
cfg=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
put('scene.html',base[:a]+'(()=>{'+s.replace('SCENE',json.dumps({n:cfg[n] for n in ('params','mouths','objects')},ensure_ascii=False))+'})();\n'+base[b:])
r=read(old/'render-left.cjs').replace("process.argv.includes('--half')?480:960","process.argv.includes('--half')?960:1920").replace('range(0,543)','range(462,1072)')
put('render.cjs',r)
cuts=[(0,187,'第六节_A门前等待_标准分屏'),(187,543,'第六节_惯性预期与左侧展开全屏'),(543,782,'第六节_飞行相机受A门扫入'),(782,1072,'第六节_门内自由飞行逐渐停下')]
enc=read(prev/'encode.py');put('encode.py',re.sub(r'^cuts=.*$',f'cuts={cuts!r}',enc,flags=re.M))
oldnames=[r[3] for r in json.loads(read(prev/'edits.json'))]
put('edits.json',json.dumps([[80532+a,80532+b,oldname,n+'.mp4'] for (a,b,n),oldname in zip(cuts[:2],oldnames)],ensure_ascii=False))
put('relink.jsx',read(prev/'relink.jsx').replace(prev.name,w.name))
s=read(old/'install.jsx').replace(old.name,w.name).replace('第六节_棋盘格俯视_加速系度规',cuts[1][2]).replace('a===80176&&b===80532','a===80719&&b===81075').replace('a<81075&&b>80532','a<81604&&b>81075')
s=s.replace('if(!joined||backup.exists)','if(!joined||!backup.exists)').replace('save();if(!project.copy(backup.fsName))throw Error("备份失败");','')
put('append.jsx',re.sub('var edits=.*?;', 'var edits='+json.dumps([[80532+a,80532+b,n+'.mp4'] for a,b,n in cuts[2:]],ensure_ascii=False)+';',s))
