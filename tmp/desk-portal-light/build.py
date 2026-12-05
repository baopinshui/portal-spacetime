from pathlib import Path
import shutil
d=Path('tmp/desk-portal-light');src=Path('tmp/desk-analogy')
s=(src/'desk.html').read_text('utf-8-sig')
def sub(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
sub('      if(half>.002){','      const rings=data.length/12;\n      if(half>.002){')
sub('return {solid,all:new Float32Array(data)}','return {rings,solid,all:new Float32Array(data)}')
sub('vertex(p,n,plain,color,M.matte);\n            }','vertex(p,n,plain,color,23);\n            }')
sub('gateState.solid=m.solid;','gateState.solid=m.solid;gateState.rings=m.rings;')
sub('if(gateState.solid){gl.bindVertexArray(gateBuffer.vao);gl.drawArrays(gl.TRIANGLES,0,gateState.solid);}','')
sub('  let key,g,ranges,ratio,track,desk,shadowBuilt=false;', (d/'bvh.js').read_text('utf-8-sig')+'\n  let key,g,ranges,ratio,track,desk,shadowBuilt=false;')
sub('if(key===undefined)root.PortalDesk.contactTexture(gl,desk.contacts);','bakeDeskBVH(desk,-g.h-.032);if(key===undefined)root.PortalDesk.contactTexture(gl,desk.contacts);')
sub("const names='layoutPivot","const names='boundsTex trisTex rimRoot rimScale referenceN coilRoot coilPivot coilPose cubeCentre halfBox aperture turn mouths[0] normals[0] layoutPivot")
mark='    if(layout&&gateState.k!==window.tableFrame){'
sub(mark,'''    const z0=-g.h-.032;
    const rotDesk=n=>[sx*n[0]-sy*n[1],sy*n[0]+sx*n[1],n[2]];
    const toWorld=p=>C.add([0,g.Y+Math.PI*g.h/2,z0],C.mul(rotDesk(p),desk.scale));
    gl.uniform3fv(U.coilPivot,toWorld([0,0,.026]));
    gl.uniform4f(U.coilPose,desk.scale*(sx*grp[0]-sy*grp[1]),desk.scale*(sy*grp[0]+sx*grp[1]),0,grp[2]);
    if(layout){
      const [A,B]=layout.gates;
      gl.uniform3fv(U['mouths[0]'],[...toWorld(A.c),...toWorld(B.c)]);
      gl.uniform3fv(U['normals[0]'],[...rotDesk(A.n),...rotDesk(B.n)]);
      gl.uniform3fv(U.cubeCentre,toWorld(layout.cube));
      gl.uniform1f(U.halfBox,layout.half*desk.scale);
      gl.uniform1f(U.aperture,layout.radius*desk.scale);gl.uniform1f(U.rimScale,layout.open);gl.uniform3fv(U.referenceN,rotDesk([0,-1,0]));
      gl.uniform2f(U.turn,-C.dot(A.n,B.n),A.n[1]*B.n[0]-A.n[0]*B.n[1]);
    }else{gl.uniform1f(U.aperture,0);gl.uniform1f(U.halfBox,0);}
'''+mark)
a=s.index('void areaLight(vec3 n,');b=s.index('vec2 sheetChart(){',a)
s=s[:a]+(d/'rays.glsl').read_text('utf-8-sig')+'\n'+(d/'area.glsl').read_text('utf-8-sig')+'\n'+s[b:]
# Local indirect light on the matte cube is an axially symmetric sky/ground
# environment. The upright gluing preserves vertical and the full dome measure.
mark='    float contact=material==1 &&'
sub(mark,'''    if(material==23){
      vec3 fill=vec3(.81,.88,1.)*(.38+.23*max(n.z,0.));
      vec3 radiance=pow(albedo,vec3(2.2))*(fill+vec3(1.,.80,.58)*1.23*key)+vec3(1.,.76,.5)*shine*spec;
      color=vec4(pow(1.-exp(-1.08*radiance),vec3(1./2.2)),1.);return;
    }
'''+mark)
# Virtual cameras only need the part of their render target sampled by the visible aperture.
mark='    gl.clearColor(...((s.focusOnly||s.stripOnly)'
sub(mark,'''    if(window.portalPass){
      const box=window.portalROI[window.portalPass-1];gl.enable(gl.SCISSOR_TEST);gl.scissor(...box);
    }
'''+mark)
sub('      gl.copyTexSubImage2D(gl.TEXTURE_2D,0,0,0,0,0,width,height);gl.activeTexture(gl.TEXTURE0);','''      const [x,y,w,h]=window.portalROI[i];
      gl.copyTexSubImage2D(gl.TEXTURE_2D,0,x,y,x,y,w,h);gl.activeTexture(gl.TEXTURE0);gl.disable(gl.SCISSOR_TEST);''')
(d/'desk.html').write_text(s,'utf8')
s=(src/'composite.js').read_text('utf-8-sig')
mark='    if(layout.open>.002){'
s=s.replace(mark,'''    if(layout.open>.002){
      const f=geom.unit(geom.sub(view.target,view.eye)),r=geom.unit([f[1],-f[0],0]);
      const up=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],focal=540/Math.tan(view.fov*Math.PI/360);
      window.portalROI=layout.gates.map(g=>{
        const screen=[];
        for(const i of [-1,1])for(const l of [-1,1]){
          const p=geom.add(g.c,geom.add(geom.mul(g.u,i*(layout.radius+.08)),[0,0,l*(layout.radius+.08)]));
          const delta=geom.sub(p,view.eye),fac=focal/geom.dot(delta,f);
          screen.push([960+fac*geom.dot(delta,r),540+fac*geom.dot(delta,up)]);
        }
        const low=[0,1].map(j=>Math.max(0,Math.floor(Math.min(...screen.map(p=>p[j])))-3));
        const high=[0,1].map(j=>Math.min(j?1080:1920,Math.ceil(Math.max(...screen.map(p=>p[j])))+3));
        return [...low,high[0]-low[0],high[1]-low[1]];
      });''')
(d/'composite.js').write_text(s,'utf8')
for k in ['initial','prefix','factor','rest','delta']:(d/(k+'.png')).write_bytes((src/(k+'.png')).read_bytes())
s=(src/'render.cjs').read_text('utf8').replace('[0,48,105,182,230,260,312,381]','[0,150,205,217,218,219,220,246,272,273,274,275,305,381]')
(d/'render.cjs').write_text(s,'utf8')
s=Path('tmp/desk-analogy-light/relink.jsx').read_text('utf8').replace('扫门连续受光','平直门拼接光照')
(d/'relink.jsx').write_text(s,'utf8')
(d/'proof.jsx').write_text(Path('tmp/desk-analogy-light/proof.jsx').read_text('utf8').replace('tmp/desk-analogy-light/','tmp/desk-portal-light/'),'utf8')
