from pathlib import Path
src=Path('tmp/pacing-0353/observers')
dst=Path('tmp/stress21')
html=(src/'desk.html').read_text(encoding='utf-8-sig')
html=html.replace('uniform vec4 trails;','uniform float stressGain;uniform vec4 trails;')
html=html.replace(' gridStrength trails',' gridStrength stressGain trails') if ' gridStrength trails' in html else html
if 'stressGain' not in next(l for l in html.splitlines() if "const names='kind eye" in l):
    html=html.replace(' gridStrength ', ' gridStrength stressGain ')
html=html.replace('gl.uniform4fv(U.trails,','gl.uniform1f(U.stressGain,s.stressGain??0);gl.uniform4fv(U.trails,')
tag='  if(trails.w>0.'
assert html.count(tag)==1
html=html.replace(tag,'''  if(kind==2 && stressGain>0.){
    // Material coordinates. Only the two circular ends of the stadium have K != 0.
    float per=4.*R+2.*3.14159265, s=per*uv.x;
    float endDistance=min(min(s-R,3.*R+3.14159265-s),s-(3.*R+3.14159265));
    float capDist=max(min(s-R,R+3.14159265-s),min(s-3.*R-3.14159265,3.*R+2.*3.14159265-s));
    float aa=max(.5*fwidth(s),.000001);
    float cap=smoothstep(-aa,aa,capDist);
    // theta in the metric is measured from the inward equatorial radius.
    float co=sin(3.14159265*uv.y);
    float minusKrel=co*(1.-h)/(1.-h*co);
    vec3 redInk=vec3(.90,.055,.09)*(.72+.28*shade);
    paper=mix(paper,redInk,cap*minusKrel*stressGain);
  }
'''.replace('    float endDistance=min(min(s-R,3.*R+3.14159265-s),s-(3.*R+3.14159265));\n','')+tag)
(dst/'desk.html').write_text(html,encoding='utf-8')
scene=(src/'scene.js').read_text(encoding='utf-8-sig')
scene=scene[:scene.rindex(' window.drawNext=k=>')]+''' window.drawNext=k=>{
   const drift=ease(0,580,k);
   const aim=model([.03,-.60,.12],lift);
   const inside=shot(model([-.54+.000167*Math.min(k,24),1.90,1.52],lift),aim,48);
   const target=add(wideAim,[0,0,.62]);
   const wide=shot(polar(target,(166+7*drift)*rad,38*rad,5.65),target,39);
   const cam=blend(inside,wide,ease(0,140,k)), trails=1-ease(0,52,k);
   const progress=[1/3,2/3,1];
   window.showPaper=true;window.filmCamera=cam;
   window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:.38*(1-ease(12,110,k)),ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[...progress,trails],stressGain:ease(338,405,k)};
   ctx.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);
   if(trails>0)progress.forEach((v,i)=>speedTag(i,v,cam,trails));
   ctx.save();
   const g=ctx.createLinearGradient(0,0,0,395);
   g.addColorStop(0,'rgba(7,13,16,.95)');g.addColorStop(.60,'rgba(7,13,16,.85)');g.addColorStop(1,'rgba(7,13,16,0)');
   ctx.globalAlpha=ease(42,95,k);ctx.fillStyle=g;ctx.fillRect(0,0,1920,395);ctx.restore();
   return composite;
 };
})();'''
(dst/'scene.js').write_text(scene,encoding='utf-8')
render=(src/'render.cjs').read_text(encoding='utf-8')
begin=render.index('const frames=')
render=render[:begin]+"const frames=check?[0,85,191,398,579]:Array.from({length:580},(_,i)=>i);\n"+render[render.index('const end=',begin):]
(dst/'render.cjs').write_text(render,encoding='utf-8')
