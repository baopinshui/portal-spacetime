from pathlib import Path
d=Path('tmp/desk-insert');base=Path('tmp/curv-travel')
h=(base/'desk.html').read_text(encoding='utf8')
def rep(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
rep('uniform bool upperPart,downward,selectedStrip;', 'uniform bool upperPart,downward,selectedStrip;uniform vec4 observer;')
rep('uniform float strokeFade,diagramRelief,gridStrength;', 'uniform float strokeFade,diagramRelief,gridStrength;uniform vec4 observer;')
rep('  if(kind!=0)world.z+=paperLift;', '''  if(kind==4){
    float B=3.14159265*stock.y,t=clamp(chart.y,0.,B),angle=(1.-observer.x)*t/stock.y;
    float halfA=.5*angle,sinc=halfA<.0001?1.-halfA*halfA/6.:sin(halfA)/halfA;
    vec2 yz=vec2(-1.,stock.y)+t*sinc*vec2(cos(halfA),-sin(halfA))+(chart.y-t)*vec2(cos(angle),-sin(angle));
    world=vec3(chart.x,yz.x,yz.y+.045);N=vec3(0.,sin(angle),cos(angle));
  }
  if(kind!=0)world.z+=paperLift;''')
rep('  return {data:new Float32Array(data),ranges};', '''  range('observerStrip',()=>{
    const B=Math.PI*h;
    for(const [lo,hi,n] of [[-1.30,0,1],[0,B,56],[B,B+1.30,1]]){
      quads(1,n,(u,v)=>{const x=.50+(u-.5)*1.05,s=lo+(hi-lo)*v;return [x,0,0,0,0,1,x,s];});
    }
  });
  return {data:new Float32Array(data),ranges};''')
# Shared material distance keeps the meridian on the correct upper and lower throat halves.
rep('  float R=stock.x,h=stock.y;\n  vec3 n=', '''  if(kind==4){
    float B=3.14159265*stock.y,t=clamp(uv.y,0.,B),angle=(1.-observer.x)*t/stock.y;
    float halfWidth=mix(.069,.495,smoothstep(.02,.94,observer.x));
    float taper=1.-smoothstep(halfWidth-.008,halfWidth+.008,abs(uv.x-.50));
    float c=B*.5+observer.z;
    float band=1.-smoothstep(B*.5-.015,B*.5+.015,abs(uv.y-c));
    float curved=pow(sin(angle),2.);
    float shade=.92-.22*(1.-observer.x)*curved;
    vec3 paper=vec3(.98,.97,.94)*shade+noisePaper(uv*.85)*.045;
    vec3 dye=vec3(.84,.12,.13);color=vec4(mix(paper,dye,taper*band*observer.y),1.);return;
  }
  float R=stock.x,h=stock.y;
  vec3 n=''')
rep('  color=vec4(paper,1.);','''  if(kind==2 && local.y<0. && observer.y>0.){
    float w=1.-smoothstep(.058,.074,abs(local.x-.50));
    paper=mix(paper,vec3(.84,.12,.13),w*observer.y);
  }
  color=vec4(paper,1.);''')
rep("focusOnly gridStrength'.split","focusOnly gridStrength observer'.split")
rep('gl.uniform1i(U.focusOnly,s.focusOnly?1:0);','gl.uniform4fv(U.observer,s.observer??[0,0,0,0]);gl.uniform1i(U.focusOnly,s.focusOnly?1:0);')
rep('...(s.focusOnly?', '...((s.focusOnly||s.stripOnly)?')
rep('gl.bindVertexArray(environment.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,desk.count);','''if(s.stripOnly){
      gl.bindVertexArray(paper.vao);gl.uniform1i(U.kind,4);gl.drawArrays(gl.TRIANGLES,...ranges.observerStrip);return canvas;
    }
    gl.bindVertexArray(environment.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,desk.count);''')
(d/'desk.html').write_text(h,encoding='utf8')
s=(base/'scene.js').read_text(encoding='utf8');a=s.index(' window.drawNext=k=>');s=s[:a]+'''
 window.drawNext=k=>{
   const reveal=ease(284,338,k),unroll=ease(352,439,k);
   const aim1=model([.25,-.25,.06],lift);
   const wide=shot(polar(aim1,129*rad,37*rad,5.48),aim1,39);
   const aim2=model([.5,-1.06+.71*unroll,.045+.25*unroll],lift);
   const side=shot(polar(aim2,(105-13*unroll)*rad,(22+17*unroll)*rad,2.28+.30*unroll),aim2,38);
   const cam=blend(blend(finalCam,wide,ease(91,221,k)),side,ease(243,369,k));
   const mark=ease(158,220,k)*(1-ease(527,566,k));
   const slide=-.84*ease(439,476,k)+1.83*ease(476,526,k)-.99*ease(526,561,k);
   const state={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,1-ease(100,161,k)],relief:1,strokeFade:0,observer:[unroll,mark,slide,0]};
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
   if(reveal<1){const full=portalEmbedding.renderFrame(0,1920,1080);if(reveal<=0)return full;ctx.globalAlpha=1;ctx.drawImage(full,0,0);}
   state.stripOnly=true;const strip=portalEmbedding.renderFrame(0,1920,1080);
   if(reveal<1){ctx.globalAlpha=reveal;ctx.drawImage(strip,0,0);}else{ctx.globalAlpha=1;ctx.drawImage(strip,0,0);}
   const mystery=ease(543,577,k);
   if(mystery>0){
     const p=model([.5,-1+Math.PI*h/2,.045+h],lift);
     const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),v=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],rel=sub(p,cam.eye);
     const scale=540/Math.tan(cam.fov*rad/2)/dot(f,rel);
     ctx.globalAlpha=mystery;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 90px "Microsoft YaHei"';ctx.fillStyle='#302e2c';ctx.fillText('?',960+dot(rel,r)*scale,540-dot(rel,v)*scale);ctx.globalAlpha=1;
   }
   return composite;
 };
})();
''';(d/'scene.js').write_text(s,encoding='utf8')
r=(base/'render.cjs').read_text(encoding='utf8');a=r.index('const frames=');b=r.index('for(const n of frames)',a)
r=r[:a]+'''const frames=check?[91,158,214,264,308,348,382,415,440,475,518,553,600]:Array.from({length:512},(_,i)=>91+i);
'''+r[b:];(d/'render.cjs').write_text(r,encoding='utf8')

