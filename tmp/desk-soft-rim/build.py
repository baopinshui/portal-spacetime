from pathlib import Path
d=Path('tmp/desk-soft-rim');base=Path('tmp/desk-develop')
h=(base/'desk.html').read_text(encoding='utf8')
def replace(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
replace('uniform float ink,fold,paperLift,ghost,flatten;', 'uniform float ink,fold,paperLift,softPaper,flatten;')
a=h.index('    if(kind!=0 && !selectedStrip && ghost<1.)');b=h.index('    if(kind==1',a);h=h[:a]+h[b:]
replace('(selectedStrip?1.:ghost)*coverage','coverage')
replace('color=vec4(paper,selectedStrip?1.:ghost);','color=vec4(paper,1.);')
replace('upperPart paperLift downward flatten ghost selectedStrip','upperPart paperLift downward flatten softPaper selectedStrip')
replace('const ghost=s.ghost??1,flatten=s.flatten??0;', 'const isolated=!!s.isolated,flatten=s.flatten??0;')
replace('gl.uniform1f(U.ghost,ghost);','gl.uniform1f(U.softPaper,s.softPaper??0);')
a=h.index('    function drawPaper(shadows)');b=h.index('    gl.enable(gl.DEPTH_TEST);',a)
h=h[:a]+'''    function drawPaper(){
      if(!window.showPaper)return;
      gl.bindVertexArray(paper.vao);
      if(!isolated)drawStock();
      drawRims(true);
    }
'''+h[b:]
replace('const shadowKey=[ghost,','const shadowKey=[isolated,')
h=h.replace('drawPaper(true);','drawPaper();').replace('drawPaper(false);','drawPaper();')
replace('gl.drawArrays(gl.TRIANGLES,upper?first:first+wall,plane);','if(!isolated)gl.drawArrays(gl.TRIANGLES,upper?first:first+wall,plane);')
# local cross-section sets rim shading independently of the hinged leaf's world height.
replace('  float grain=noisePaper(tex', '''  if(softPaper>0.){
    vec3 geom=normalize(N);
    float front=smoothstep(-.32,.32,dot(geom,view));
    float topLight,backLight,unused;
    areaLight(geom,view,20.,topLight,unused);
    areaLight(-geom,view,20.,backLight,unused);
    float light=mix(backLight,topLight,front)*.76+.12*(topLight+backLight);
    float sky=.5+.5*geom.z*(2.*front-1.);
    float meridian=kind==2?sin(3.14159265*uv.y):0.;
    float localShade=(.075*fold*fold+.18*meridian*meridian)*(selectedStrip?1.-flatten:1.);
    float diffuse=.745+.112*sky+.096*(1.-exp(-1.45*light))-.22*localShade;
    shade=mix(shade,diffuse,softPaper);
  }
  float grain=noisePaper(tex''')
(d/'desk.html').write_text(h,encoding='utf8')
s=(base/'scene.js').read_text(encoding='utf8')
s=s.replace(' window.drawNext=frame=>{',''' const composite=document.createElement('canvas');
 composite.width=1920;composite.height=1080;
 const ctx=composite.getContext('2d',{alpha:false});
 window.drawNext=frame=>{''')
a=s.index('   return portalEmbedding.renderFrame(')
s=s[:a]+'''   state.softPaper=ease(1170,1274,frame);
   const opacity=state.ghost??1;
   const all=portalEmbedding.renderFrame(0,1920,1080);
   if(opacity>=1)return all;
   // Both passes resolve their own opaque depth, decals and shadows. Dissolving
   // the whole paper assembly avoids revealing back faces at the first fade frame.
   ctx.globalAlpha=1;ctx.drawImage(all,0,0);
   state.isolated=true;
   const strip=portalEmbedding.renderFrame(0,1920,1080);
   ctx.globalAlpha=1-opacity;ctx.drawImage(strip,0,0);
   return composite;
 };
})();
'''
(d/'scene.js').write_text(s,encoding='utf8')
r=(base/'render.cjs').read_text(encoding='utf8')
a=r.index('const frames=');b=r.index('const end=',a)
r=r[:a]+'''const frames=check?[1124,1260,1290,1320,1350,1380,1410,1440,1456,1457,1465,1480,1510,1550,1585,1944]:Array.from({length:821},(_,i)=>1124+i);
'''+r[b:]
r=r.replace("'-force_key_frames','18.733333333',","").replace("combined.mp4","soft.mp4")
(d/'render.cjs').write_text(r,encoding='utf8')
