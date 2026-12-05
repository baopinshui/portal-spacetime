from pathlib import Path
import base64
import json
w=Path(__file__).resolve().parent
src=w.parent/'chapter-five-grid-orbit'
old=(src/'scene.html').read_text('utf8')
p,rig=old.split('<script>window.drawDeskDoors=',1)
rig=rig[:rig.index('</script>')]
def rep(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def patch(a,b):
    global rig
    rig=rep(rig,a,b)
patch('uniform float morph,section,opacity,open;', 'uniform float morph,section,opacity,open,faceLight;')
patch('rgb=mix(rgb,texture(vista,gl_FragCoord.xy/vec2(1920.,1080.)).rgb,open);',
      '''rgb=mix(rgb,texture(vista,gl_FragCoord.xy/vec2(1920.,1080.)).rgb,open);
       rgb=mix(rgb,vec3(.44,.99,.74),.77*faceLight);''')
patch("kind opacity open vista'.split","kind opacity open vista faceLight'.split")
patch('  function gridAt(center, yaw, observer) {','''  let phase;
  function gridAt(center, yaw, observer) {''')
patch('const point = p => add(center,rot(mul(p,halfSize),yaw));','''const point = p => {
      let [x,y,z]=p;
      if(phase.bend>0){
        const r2=x*x+z*z;
        const waist=1-.49*phase.bend*Math.exp(-2.9*y*y);
        const normal=1-.84*phase.bend*Math.exp(-2.3*r2);
        x*=waist;z*=waist;y*=normal;
      }
      return add(center,rot(mul([x,y,z],halfSize),yaw));
    };''')
patch('      const channel = (lo,hi) => Math.round(lo+(hi-lo)*t);','''      if(phase.grid>0){
        const blend=(lo,hi,hot)=>Math.round((lo+(hi-lo)*t)*(1-.87*phase.grid)+hot*.87*phase.grid);
        return 'rgba('+blend(211,246,255)+','+blend(236,255,180+23*t)+','+blend(225,252,89+30*t)+','+(.72+.18*t+.08*phase.grid)+')';
      }
      const channel = (lo,hi) => Math.round(lo+(hi-lo)*t);''')
patch('context.beginPath();context.moveTo(...a);context.lineTo(...b);context.stroke();','''context.beginPath();context.moveTo(...a);
      if(phase.bend>0){
        const steps=12;
        for(let j=1;j<steps;j++){
          const t=j/steps,m=[p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1]),p[2]+t*(q[2]-p[2])];
          context.lineTo(...projectLocal(lattice.point(m)));
        }
        context.lineWidth+=phase.grid*.80;
      }
      context.lineTo(...b);context.stroke();''')
patch('    strokeGrid(ctx,bottom,shadow,\'#123a36\',4.3,.07*alpha);', '''    if(phase.bend>0){
      ctx.save();ctx.strokeStyle='#123a36';ctx.beginPath();
      for(const [a,b] of bottom){
        ctx.moveTo(...shadow(a));
        for(let j=1;j<=12;j++)ctx.lineTo(...shadow(a.map((v,k)=>v+(b[k]-v)*j/12)));
      }
      ctx.lineWidth=4.3;ctx.globalAlpha=.07*alpha;ctx.stroke();
      ctx.lineWidth=1.7;ctx.globalAlpha=.13*alpha;ctx.stroke();ctx.restore();return;
    }
    strokeGrid(ctx,bottom,shadow,'#123a36',4.3,.07*alpha);''')
marks=(w/'marks.js').read_text('utf8').replace('__CHAPTER_ONE_CROSS__',base64.b64encode((w.parent/'paper-collapse/cross.png').read_bytes()).decode('ascii'))
patch('  return (centers,yaw,e,g,alpha)=>{',marks+'''
  return (centers,yaw,e,g,alpha,nextPhase)=>{
    phase=nextPhase;
    gl.uniform1f(loc.faceLight,phase.face);''')
patch('    return out;','    drawMarks(phase);\n    return out;')
(w/'scene.html').write_text(p+'<script>window.drawDeskDoors='+rig+'</script><script>'+
    (w/'shot.js').read_text('utf8')+'</script></body></html>','utf8')
r=(src/'render.cjs').read_text('utf8')
r=rep(r,'const option=',"await ev('window.deskMarkReady.then(()=>true)');\nconst option=")
(w/'render.cjs').write_text(rep(rep(r,'length:1702','length:730'),'(889+i)','i'),'utf8')
names=['第五节_双门绕转与非零惯性力','第五节_门面高亮与门外网格内凹','第五节_门侧视与平直外部']
cuts=[63856,64121,64386,64586]
rows=[(cuts[i]-cuts[0],cuts[i+1]-cuts[i],n) for i,n in enumerate(names)]
en=(src/'encode.py').read_text('utf8')
a=en.index('clips =');b=en.index('\n',a)
(w/'encode.py').write_text((en[:a]+'clips = '+repr(rows)+en[b:]).replace('range(1702)','range(730)'),'utf8')
setup=(w.parent/'chapter-five-inertial-limit/install.jsx').read_text('utf8')
a=setup.index('    var edits=');b=setup.index('    if(!p',a)
setup=setup[:a]+'    var edits='+json.dumps([[cuts[i],cuts[i+1],v+'.mp4'] for i,v in enumerate(names)],ensure_ascii=False)+';\n'+setup[b:]
for a,b in [('chapter-five-inertial-limit',w.name),('第五节_折纸开孔与半透明副本','第五节_纸面认同与非惯性门横向压强'),('60843','62445'),('61265','63856'),('62020','64586'),('61740','63856')]:
    setup=setup.replace(a,b)
(w/'install.jsx').write_text(setup,'utf8')
proof=(w.parent/'chapter-five-andrew-paper/proof.jsx').read_text('utf8')
proof=proof.replace('chapter-five-andrew-paper',w.name).replace('62445+','63856+')
proof=proof.replace('[-1,0,203,395,500,612,632,718,801,940,1041,1110,1266,1302,1410]','[-1,0,264,265,350,387,416,465,520,530,585,665,729]')
(w/'proof.jsx').write_text(proof,'utf8')
