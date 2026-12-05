from pathlib import Path
d=Path('tmp/curv-travel'); src=Path('tmp/desk-locality')
h=(src/'desk.html').read_text(encoding='utf8')
def rep(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
rep('uniform float strokeFade,diagramRelief;','uniform float strokeFade,diagramRelief,gridStrength;\nuniform bool focusOnly;')
rep('void main(){\n  if(shadowPass){','''void main(){
  if(focusOnly && !shadowPass){
    if(kind!=2)discard;
    float P=4.*stock.x+6.2831853;
    float s=uv.x*P;if(s>P-stock.x)s-=P;
    float u=stock.x-s;
    if(u< -1.52 || u>3.04)discard;
  }
  if(shadowPass){''')
rep('  color=vec4(paper,1.);','''  if(kind==2 && gridStrength>0.){
    float P=4.*R+6.2831853, s=uv.x*P;
    if(s>P-R)s-=P;
    float u=R-s;
    vec2 coord=vec2(u/(u<0.?.24:.38),8.*uv.y);
    vec2 dist=abs(fract(coord+.5)-.5)/max(fwidth(coord),vec2(.00001));
    float line=1.-smoothstep(.25,1.35,min(dist.x,dist.y));
    paper=mix(paper,paper*.82,gridStrength);
    paper=mix(paper,vec3(.36,.395,.41),line*gridStrength*.82);
  }
  color=vec4(paper,1.);''')
rep("strokeFade diagramRelief'.split","strokeFade diagramRelief focusOnly gridStrength'.split")
rep('gl.uniform1f(U.diagramRelief,s.relief??0);','gl.uniform1i(U.focusOnly,s.focusOnly?1:0);gl.uniform1f(U.gridStrength,s.gridStrength??0);gl.uniform1f(U.diagramRelief,s.relief??0);')
rep('gl.uniform1i(U.shadowPass,0);gl.viewport','gl.clearColor(...(s.focusOnly?[19/255,22/255,26/255,1]:[.039,.049,.060,1.]));gl.uniform1i(U.shadowPass,0);gl.viewport')
(d/'desk.html').write_text(h,encoding='utf8')
s=(src/'scene.js').read_text(encoding='utf8');a=s.index(' window.drawNext=k=>');s=s[:a]+''' const lift=last.state.lift-3.53;
 const startAim=model([.62,.14,.175],lift),endAim=model([.68,-.55,-.05],lift);
 const viewTurn=ease(104,963,962);
 const startCam=shot(polar(startAim,(-250+4.5*viewTurn)*rad,(46+4*viewTurn)*rad,6.38),startAim,38);
 const direction=unit([.21,.94,.53]),distance=2.58,fov=36;
 const finalCam=shot(add(endAim,mul(direction,distance)),endAim,fov);
 window.drawNext=k=>{
   const cam=blend(startCam,finalCam,ease(0,89,k));
   const hide=ease(97,142,k);
   const state={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:1,softPaper:1,diagram:[1,0,1,1-ease(96,138,k)],relief:1,strokeFade:0};
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
   if(hide<1){
     const full=portalEmbedding.renderFrame(0,1920,1080);if(hide===0)return full;
     ctx.globalAlpha=1;ctx.drawImage(full,0,0);
   }
   state.focusOnly=true;state.gridStrength=ease(133,162,k);
   const samePatch=portalEmbedding.renderFrame(0,1920,1080);
   if(hide===1)return samePatch;
   ctx.globalAlpha=hide;ctx.drawImage(samePatch,0,0);return composite;
 };
})();
'''
(d/'scene.js').write_text(s,encoding='utf8')
r=(src/'render.cjs').read_text(encoding='utf8');a=r.index('const frames=');b=r.index('ws.close()',a)
r=r[:a]+'''const frames=check?[0,45,89,96,120,142,162]:Array.from({length:163},(_,i)=>i);
for(const n of frames){const v=await ev('drawNext('+n+').toDataURL("image/jpeg",.98).split(",")[1]');fs.writeFileSync(path.join(dir,'f'+n+'.jpg'),Buffer.from(v,'base64'));}
'''+r[b:];(d/'render.cjs').write_text(r,encoding='utf8')


