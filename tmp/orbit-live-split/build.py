from pathlib import Path
d=Path('tmp/orbit-live-split');old=Path('tmp/thick-zero-orbit');prev=Path('tmp/outer-rim-ba')
s=(old/'orbit.js').read_text('utf-8-sig').replace('async function (priorImage, previous)','function (previous)')
start=s.index('  setParameters(');end=s.index('  const output=',start)
s=s[:start]+'''  let g=geometry,a=g.a,h=g.h;
  const R=g.R,frames=759;
'''+s[end:]
src=(prev/'left.js').read_text('utf8')
shape=src[src.index('  const shape='):src.index('  const out=')]
trace=src[src.index('  function trace('):src.index('  function diagram(')].replace('Math.abs(p[0])>3.45||p[1]<-4.35||p[1]>6.84','Math.abs(p[0])>R+1.48||p[1]<-4.35||p[1]>6.84 || Math.abs(s.state.q[0])>1e10') # adjust x to fit receiver and real paper
trace=trace.replace('Math.abs(p[0])>R+1.48','Math.abs(p[0])>R+2.5').replace(' || Math.abs(s.state.q[0])>1e10','')
trace=trace.replace('if(next.state.chart===0&&st.chart!==0)', 'if(next.state.chart===0 && (st.chart!==0 || h===0 || Math.hypot(...next.state.q.map((v,i)=>v-st.q[i]))>1))')
s=s.replace('  const first=',shape+trace+'''  const desk=rayDesk.contentWindow;
  const scale=.34/.3,midZ=-.35+.68*(.35+.5*(.045-.4+.045+23.7));
  const world=p=>[1-scale*p[0],16.36-scale*p[1],midZ+scale*p[2]];
  const first=''')
s=s.replace('    const theta=', '''    const amount=ease(n/205);
    const nextA=mix(before.a,2*before.a,amount),nextH=mix(before.h,0,amount);
    if(params.a!==nextA||params.h!==nextH){
      window.ballSize=1-amount;
      setParameters({R:before.R,a:nextA,h:nextH},false);g=geometry;a=g.a;h=g.h;
    }
    const theta=''',1) if False else s.replace('    const theta=first', '''    const amount=ease(n/205);
    const nextA=mix(before.a,2*before.a,amount),nextH=before.h*(1-amount);
    if(params.a!==nextA||params.h!==nextH){
      window.ballSize=1-amount;
      setParameters({R:before.R,a:nextA,h:nextH},false);g=geometry;a=g.a;h=g.h;
    }
    const theta=first''')
s=s.replace('mix(65*Math.PI','mix(115*Math.PI').replace('PortalStudioCore.install(camera,{state','const actual={state,side').replace("].map(v=>[0,...v])});", "].map(v=>[0,...v])};\n    PortalStudioCore.install(camera,actual);")
start=s.index('    const opening=');end=s.index('    window.frameDiagnostics',start)
s=s[:start]+'''    settings.fov=97;
    draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
    ctx.drawImage(canvas,0,0,960,1080,0,0,960,1080);
    const data=trace(actual,97,n), rec=data.receiver;
    const broad=ease(n/140),aim=[mix(.76+.26*rec[0],.35+.47*rec[0],broad),mix(.42*rec[1],.47*rec[1],broad),-.55*rec[2]];
    const span=mix(5.35,6.65,broad),az=.089,tilt=mix(40,51,broad)*Math.PI/180;
    const eye=[aim[0]-span*Math.cos(az),aim[1]-span*Math.sin(az),aim[2]+span*Math.tan(tilt)];
    desk.followCamera={eye:world(eye),target:world(aim),fov:62};
    desk.flowTime=(3580+n)/60;desk.activeSide=side;desk.markOpacity=1;desk.quiet=0;
    desk.setRayGeometry(data);
    ctx.drawImage(desk.paintDiameter(desk.flowTime),960,0);
    ctx.fillStyle='#f5f5f0';ctx.fillRect(958,0,4,1080);
'''+s[end:]
s=s.replace('{n,theta,side,rad,clearance','{n,a,h,rays:data.rays.length,theta,side,rad,clearance')
(d/'orbit.js').write_text(s,'utf8')
s=(old/'render.cjs').read_text('utf8');s=s.replace('if(!label && ((i===0 && p[0]>0)||(i===1 && p[0]<0)))continue;', 'const ball=(!label && ((i===0 && p[0]>0)||(i===1 && p[0]<0)))?(window.ballSize??1):1;if(ball===0)continue;').replace(".replace('syncParameters();", """.replace('[.095*S,.095*S,.095*S]','[.095*S*ball,.095*S*ball,.095*S*ball]').replace('syncParameters();""")
deskboot=(prev/'render.cjs').read_text('utf8');block=deskboot[deskboot.index('await ev("window.rayDesk'):deskboot.index('const check=')]
block=block.replace("installDiameterDesk(rayPanel,'+mode+' );","") if False else block.replace("installDiameterDesk(rayPanel,'+mode+');true","installDiameterDesk({R:2,a:.3,h:.12},3);true")
a0=s.index('const info=');b0=s.index('const check=',a0)
s=s[:a0]+block+"const info=await ev('startOrbit('+fs.readFileSync('tmp/single-rim/storyboard.json','utf8')+')');console.log(info);\n"+s[b0:]
s=s.replace('[0,35,92,170,265,355,435,520,570,575,580,590,610,665,720,758]','[0,15,70,120,180,196,200,204,205,265,360,500,578,579,580,600,700,758]')
(d/'render.cjs').write_text(s,'utf8')
s=(prev/'desk.js').read_text('utf8').replace('const {a,h,R}=data;', 'let {a,h,R}=data;').replace('  const rays=data.rays','  a=data.a;h=data.h;doc.params={a,h,R};\n  const rays=data.rays').replace('}; window.setRayGeometry(data);','};')
(d/'desk.js').write_text(s,'utf8')
s=(prev/'desk.html').read_text('utf8')
s=s.replace('X=R+5,Y=15,perimeter','X=3.5/params.a,Y=4.5/params.a,perimeter')
s=s.replace('sigma/radius','(radius===0?(sigma<=0?0:Math.PI):sigma/radius)')
s=s.replace('theta=fold*lengthOnArc/h','theta=fold*(h==0.?(s>0.?3.14159265:0.):lengthOnArc/h)')
s=s.replace('world.y+=8.*smoothstep','world.y+=8.*(.15*stock.x)*smoothstep')
s=s.replace('world=mix(vec3(0.,stock.w+1.57079632679*stock.y,.045-stock.y),world,.5);','world.xy*=6.666666667/stock.x;world.z=(world.z-.045-paperLift)*6.666666667/stock.x+.045+paperLift;world=mix(vec3(0.,15.+1.57079632679*.4,.045-.4),world,.5);').replace('(stock.w+1.57079632679*stock.y)*.5+2.','(15.+1.57079632679*.4)*.5+2.')
s=s.replace('desk=root.PortalDesk.build(g);','desk=desk||root.PortalDesk.build(F.geometry({R:2,a:.3,h:.12}));')
s=s.replace('const deskZ=-g.h-.032','const deskZ=-.4-.032')
s=s.replace('float inner=smoothstep','float inner=h==0.?0.:smoothstep')
s=s.replace('const shadowKey=[isolated','const shadowKey=[next,isolated')
# At h=0 render only the observer sheet where the two leaves occupy the identical plane.
s=s.replace('bool upper=unscaledPaper.z>paperLift+.045;', '''bool upper=unscaledPaper.z>paperLift+.045;
  if(stock.y==0. && kind==1 && (leaf>0.)!=(markerAlpha>0.99))discard;''')
s=s.replace('bool sheetA=unscaledPaper.z>paperLift+.045;', 'bool sheetA=stock.y==0.?leaf>0.:unscaledPaper.z>paperLift+.045;')
# A is the first plane (negative leaf for downward=false, inspect exact normal below).
s=s.replace('gl.uniform2fv(U.sheetOpacity,window.sheetOpacity', 'gl.uniform1f(U.markerAlpha,window.activeSide===1?.985:1);gl.uniform2fv(U.sheetOpacity,window.sheetOpacity')
s=s.replace('gl.uniform1f(U.markerAlpha,window.markOpacity??1)','gl.uniform1f(U.markerAlpha,window.activeSide===1?.985:1)')
(d/'desk.html').write_text(s,'utf8')
