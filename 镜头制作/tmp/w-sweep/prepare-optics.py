from pathlib import Path
import re
d=Path('tmp/w-sweep')
s=Path('portal_realtime_v3_3.html').read_text('utf8')
src=re.search(r'<script id="fragmentShader"[^>]*>(.*?)</script>',s,re.S).group(1)
# The ordinary finite-thickness shader from the release; the editing scene supplies the exterior material.
a=src.index('void main(){',src.index('float scene4('))
pre,main=src[:a],src[a:]
main=main.replace('  float energy=-past.x;','  float energy=-past.x;')
main=main.replace('float ts=chart>=3?FAR:scene4(chart,q,shadeK.yzw,rayTime,shadeK.x);','float ts=FAR;')
main=main.replace('float tm=pmHit(q,v,rayTime,rayDT,m,min(ts,tp));','float tm=mouthHit(q,v,rayTime,rayDT,m,min(ts,tp));')
main=main.replace('if(tp>=ts||tp>FAR*.5){','''if(tp>=ts||tp>FAR*.5){
        if(events==0)discard;
        outColor=vec4(deskColor(q,v),1.);return;''')
main=main.replace('if(uDebug==8){','''if(events==0){
        if(hitMouth!=selectedMouth)discard;
        vec3 hit=q+v*tp,L=transpose(basis(hitMouth))*(hit-center(hitMouth));
        float phi=mod(atan(L.y,L.x)+2.*PI,PI);
        if(phi>PI*sweepPart||hit.z>cutHeight)discard;
      }
      if(uDebug==8){''')
main=main.replace('&&emptyFaceSegment(chart,q,end)','')
# Remove release diagnostics display after the ray loop. Report unresolved samples as diagnostics during QA.
main=main[:main.index('  if(done&&nearestRow>=0)')]+'''  outColor=vec4(1.,0.,1.,1.);
}'''
# Static mouths have no proper-motion tracks or velocities.
pre=pre.replace('uniform int uProperPairs[8],uProperStages,uProperPasses;','const int uProperPairs[8]=int[8](0,0,0,0,0,0,0,0);uniform int uProperStages,uProperPasses;')
shell=Path('tmp/desk-properties/shell.js').read_text('utf8')
head=shell[shell.index(' const tris='):shell.index(' function compile(')]
head=head.replace('pos.push([co*x+si*y,-si*x+co*y,data[t+2]/worldScale]);','pos.push([data[t],data[t+1],data[t+2]+deskZ]);')
init=shell[shell.index(' function bind(slot,name)'):shell.index('\n}',shell.index(" bind(2,'art')"))]
# Use the actual desk triangles, points and the stationery atlas, with its original UV coordinates.
bvh=shell[shell.index(' vec4 node(int'):shell.index(' void main(){vec2 px=')]
trace=shell[shell.index(' int stack[40]'):shell.index(' frag=vec4(rgb,1.);')]
trace=trace.replace('vec3(.039,.049,.060)','vec3(.090,.098,.096)').replace('vec3 delta=vec3(-4.8,4.18,4.7)-ep;', 'vec3 delta=deskLight-ep;')
# The rendering scene is in world units instead of its desk-local authoring units.
trace=trace.replace('l*45./(12.+dot(delta,delta))','l*45./(12.+dot(delta,delta)/(deskScale*deskScale))')
extra='uniform sampler2D nodes,tri,art;uniform int selectedMouth;uniform float cutHeight,sweepPart,deskScale;uniform vec3 deskLight;\n'+bvh+'\nvec3 deskColor(vec3 ro,vec3 rd){vec3 invD=1./rd;\n'+trace+'return rgb;}\n'
(d/'v33.frag').write_text(pre+extra+main,'utf8')
(d/'bvh.js').write_text('function bindDesk(sg,shellProgram){const {data,scale:worldScale,cy}=window.shellEnvironment;const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];\n'+head+init+'\n}', 'utf8')
desk=Path('tmp/hyper-gate/desk.html').read_text('utf8')
desk=desk.replace('uniform float deskZ;','uniform float deskZ;uniform vec2 profileSize;',1)
desk=desk.replace('  if(kind!=0)world.z+=paperLift;','''  if(kind==1||kind==2||kind==3){
    vec2 dim=profileSize;
    float x=abs(world.x),y=abs(world.y),r=stock.x,a=dim.y;
    world.x=sign(world.x)*(min(x,r)*dim.x/r+min(max(x-r,0.),1.)*a+max(x-r-1.,0.));
    world.y=sign(world.y)*(min(y,1.)*a+max(y-1.,0.));
    world.z=(world.z-(stock.y+.045))*a+stock.y+.045;
    N=normalize(N/vec3(x<=r?dim.x/r:x<=r+1.?a:1.,y<=1.?a:1.,a));
  }
  if(kind!=0)world.z+=paperLift;''')
desk=desk.replace("const names='kind eye right", "const names='profileSize kind eye right").replace("gl.uniform1f(U.roomScale,desk.scale);","gl.uniform1f(U.roomScale,desk.scale);").replace("gl.uniform1f(U.softPaper,s.softPaper??0);","gl.uniform2fv(U.profileSize,window.wProfile||[g.R,1]);gl.uniform1f(U.softPaper,s.softPaper??0);")
(d/'desk.html').write_text(desk,'utf8')
r=(d/'render.cjs').read_text('utf8').replace("file=path.join(sourceDir,'desk.html')","file=path.join(dir,'desk.html')")
r=r.replace("await ev(source('base.js')", "await ev('window.releaseShader='+JSON.stringify(fs.readFileSync(path.join(dir,'v33.frag'),'utf8')));\nawait ev(source('base.js')").replace("source('common.js')+fs.readFileSync", "source('common.js')+fs.readFileSync(path.join(dir,'bvh.js'),'utf8')+fs.readFileSync(path.join(dir,'optics.js'),'utf8')+fs.readFileSync")
(d/'render.cjs').write_text(r,'utf8')
