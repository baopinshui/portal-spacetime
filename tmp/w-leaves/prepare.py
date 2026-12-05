from pathlib import Path
out=Path('tmp/w-leaves'); src=Path('tmp/w-sweep')
s=(src/'desk.html').read_text('utf8')
s=s.replace('uniform float deskZ;uniform vec2 profileSize;', '''uniform float deskZ;uniform vec2 profileSize;
uniform int sliceMode;
uniform vec3 slicePivot,sliceTravel;
uniform vec4 slicePose; // yaw cosine, yaw sine, uniform size, separation
uniform float sliceLift;''',1)
s=s.replace('  if(shadowPass){gl_Position=lightMatrix*vec4(world,1.);return;}','''  if(sliceMode!=0 && (kind==1||kind==2)){
    // A single sheet at each end; interior samples belong to the original throat.
    float t=kind==1?(leaf>0.?0.:1.):chart.y;
    float station=kind==2&&sliceMode==2?floor(4.*t+.5)*.25:t;
    vec3 p=world-slicePivot;
    mat2 yaw=mat2(slicePose.x,slicePose.y,-slicePose.y,slicePose.x);
    p.xy=yaw*p.xy;N.xy=yaw*N.xy;
    p.z+=.5*stock.y*profileSize.y*(1.-cos(3.14159265359*station))*slicePose.w;
    world=slicePivot+p*slicePose.z+(2.*station-1.)*sliceTravel+vec3(0.,0.,sliceLift);
  }
  if(shadowPass){gl_Position=lightMatrix*vec4(world,1.);return;}''',1)
s=s.replace('uniform vec2 cageState;\nvoid main(){','''uniform vec2 cageState;uniform int sliceMode;
void main(){
  if(sliceMode!=0&&kind==1&&abs(leaf)<.5)discard;
  if(kind==2&&sliceMode>=2){
    float station=floor(uv.y*4.+.5)*.25;
    if(sliceMode==3||station<=0.||station>=1.||abs(uv.y-station)>.022)discard;
    if(!shadowPass){color=vec4(.73,.91,.87,1.);return;}
  }''',1)
s=s.replace("const names='profileSize kind", "const names='sliceMode slicePivot sliceTravel slicePose sliceLift profileSize kind")
s=s.replace('    const isolated=!!s.isolated,','''    const slice=window.wSlices;
    gl.uniform1i(U.sliceMode,slice?slice.mode:0);
    if(slice){gl.uniform3fv(U.slicePivot,slice.pivot);gl.uniform3fv(U.sliceTravel,slice.travel);
      gl.uniform4fv(U.slicePose,slice.pose);gl.uniform1f(U.sliceLift,slice.lift);}
    const isolated=!!s.isolated,''')
s=s.replace('!!window.showPaper].join', '!!window.showPaper,slice&&[slice.mode,slice.pose,slice.travel,slice.lift,window.wProfile]].join')
(out/'desk.html').write_text(s,'utf8')
s=(src/'scene.js').read_text('utf8')
s=s.replace('function gate(cam,c,other,t,ghost,cut,outline,body,mark)','function gate(cam,c,other,t,ghost,cut,outline,body,mark)')
s=s.replace("set('Ap',window.wProfile[1]);","set('Ap',window.wProfile[1]*(1-(ghost?h*Math.sin(Math.PI*c.station)*(1-ease(0,.88,t)):0)));")
s=s.replace('const spacing=ease(5,82,k), turn=travel(87,199,k,.21),liftUp=ease(83,158,k);','const spacing=ease(32,99,k), turn=travel(102,199,k,.21),liftUp=ease(100,158,k);')
s=s.replace('const paperOff=ease(94,151,k),ghost=ease(42,80,k)*(1-ease(170,214,k));','const paperOff=ease(108,155,k),handoff=ease(82,100,k),ghost=handoff*(1-ease(170,214,k));')
s=s.replace('const proportion=ease(21,102,k);','const proportion=ease(32,100,k);')
s=s.replace('     return {center:q,size,u:U,v:V};','''     const station=i/4;
     q[2]-=.5*h*window.wProfile[1]*(1-Math.cos(pi*station))*(1-spacing)*size;
     return {center:q,size,u:U,v:V,station};''')
a=s.index('   if(k<=5)');b=s.index('     const ring=marks',a)
s=s[:a]+'''   window.wSlices=null;
   const hingeFade=ease(2,25,k),extract=ease(24,41,k),marks=ease(92,111,k),sliceGlow=ease(288,315,k);
   const slice={pivot:mouth,travel:mul(line4,3.88*spacing),pose:[U[0],U[1],size,spacing],lift:.95*liftUp};
   function pass(mode,alpha){
     if(alpha<=0)return;
     window.wSlices=mode?{...slice,mode}:null;window.showPaper=true;
     ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(render(cam,'normal'),0,0);ctx.restore();
   }
   if(hingeFade<1){pass(0,1);pass(1,hingeFade);return composite;}
   if(extract<1)pass(1,1);
   if(extract>0&&paperOff<1){
     // Draw in depth order in the desk renderer, so the closer thin sheet hides any sections behind it.
     // Dissolve between the unsliced wall and only the physical bands cut from it.
     pass(3,extract);
     pass(2,extract*.75*(1-handoff));
   }
   window.wSlices=null;
   if(paperOff>0){
     window.showPaper=false;ctx.save();ctx.globalAlpha=paperOff;ctx.drawImage(render(cam,'bare'),0,0);ctx.restore();
   }
   if(regrow>0)ground(cam,ends[4],regrow,false);
   guide(cam,ends,.82*ease(51,87,k)*(1-ease(170,214,k)));
   for(let i=0;i<5;i++){
     const c=ends[i],right=i===4;
     if(i>0&&i<4){gate(cam,c,null,turn,true,10,ghost*.80,ghost*.19,0);continue;}
     if(right&&regrow>0)paper(cam,c,regrow);
     const weight=1;
'''+s[b:]
a=s.index('   if(k<24)');b=s.index('   return composite;',a)
s=s[:a]+s[b:];(out/'scene.js').write_text(s,'utf8')
r=(src/'render.cjs').read_text('utf8').replace("sourceDir=path.resolve(dir,'../hyper-gate'),","prior=path.resolve(dir,'../w-sweep'),sourceDir=path.resolve(dir,'../hyper-gate'),")
for n in ["process.env.OPT_SHADER||'release-desk.frag'","'bvh.js'","'optics.js'"]:
 r=r.replace('path.join(dir,'+n+')','path.join(prior,'+n+')')
r=r.replace('[0,40,78,102,139,172,197,220,249,282,318,356,398,437]','[0,12,25,36,49,64,80,96,113,139,220,437]')
(out/'render.cjs').write_text(r,'utf8')
