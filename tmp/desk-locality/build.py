from pathlib import Path
base=Path('tmp/desk-soft-rim');d=Path('tmp/desk-locality')
h=(base/'desk.html').read_text(encoding='utf8')
def rep(a,b):
 global h
 assert h.count(a)==1
 h=h.replace(a,b)
rep('uniform bool selectedStrip;','uniform bool selectedStrip;\nuniform vec4 diagram;')
rep('void main(){\n  if(shadowPass){','''float drawnLine(vec2 p,vec2 a,vec2 b,float phase,float radius){
  if(phase<=0.)return 0.;
  vec2 axis=b-a;
  float u=clamp(dot(p-a,axis)/dot(axis,axis),0.,phase);
  float dist=length(p-a-u*axis),aa=max(fwidth(dist)*.60,.0001);
  return (1.-smoothstep(radius-aa,radius+aa,dist))*smoothstep(0.,.025,phase);
}
void main(){
  if(shadowPass){''')
rep('  color=vec4(paper,1.);','''  vec3 local=unscaledPaper-vec3(0.,0.,paperLift+.045);
  if(kind==2){
    float curve=sin(3.14159265*uv.y);
    paper*=1.-.13*curve*curve*diagramRelief;
  }
  if(diagram.y>0. && kind==1 && abs(leaf)>.99 && local.z>0.){
    const vec2 a[5]=vec2[5](vec2(-3.30,1.91),vec2(3.12,-1.92),vec2(-2.87,-2.12),vec2(1.93,2.10),vec2(1.28,-2.10));
    const vec2 b[5]=vec2[5](vec2(2.92,1.22),vec2(-3.27,-1.18),vec2(-3.14,1.79),vec2(3.37,-.91),vec2(3.29,-.70));
    const vec3 dyes[5]=vec3[5](vec3(.015,.435,.79),vec3(.96,.43,.035),vec3(.85,.115,.185),vec3(.24,.23,.64),vec3(.04,.54,.35));
    for(int i=0;i<5;i++){
      float phase=smoothstep(float(i)*.12,.51+float(i)*.12,diagram.x);
      float coverage=drawnLine(local.xy,a[i],b[i],phase,.021);
      paper=mix(paper,dyes[i],coverage*diagram.y);
    }
  }
  if(diagram.w>0.){
    // Two finite straight meridians on the upper mouth. On either side the
    // same distance field continues across the seam between paper and collar.
    float xmax=mix(-R,R,diagram.z);
    vec3 v=vec3(local.x-clamp(local.x,-R,xmax),abs(local.y)-1.,local.z-h);
    float distance=length(v),aa=max(.6*fwidth(distance),.0001);
    float outline=1.-smoothstep(.041-aa,.041+aa,distance);
    float core=1.-smoothstep(.027-aa,.027+aa,distance);
    paper=mix(paper,vec3(.55,.245,.012),outline*diagram.w);
    paper=mix(paper,vec3(1.,.68,.08),core*diagram.w);
  }
  color=vec4(paper,1.);''')
rep("flatten softPaper selectedStrip'.split","flatten softPaper selectedStrip diagram'.split")
rep('gl.uniform1f(U.softPaper,s.softPaper??0);','gl.uniform4fv(U.diagram,s.diagram??[0,0,0,0]);gl.uniform1f(U.softPaper,s.softPaper??0);')
(d/'desk.html').write_text(h,encoding='utf8')
s=(base/'scene.js').read_text(encoding='utf8');a=s.index(' window.drawNext=frame=>');b=s.index('   const opacity=',a)
s=s[:a]+''' const last=demonstrate(1944);
 window.drawNext=k=>{
   const rise=ease(0,137,k), flatten=1-ease(0,70,k);
   const lift=last.state.lift-3.53*ease(10,161,k);
   const ghost=.033+.967*ease(28,112,k);
   const strokeFade=1-ease(26,90,k);
   const lines=ease(0,1,(k-72)/153),opacityLines=ease(66,97,k)*(1-ease(334,449,k));
   const edge=ease(609,729,k),edgeOpacity=ease(609,646,k);
   const viewTurn=ease(104,963,k),closer=ease(430,655,k);
   const aim=model([.62,.14,.045+.13],lift);
   const yaw=(-250+4.5*viewTurn)*rad,alt=(46+4*viewTurn)*rad;
   const dest=shot(polar(aim,yaw,alt,6.63-.25*closer),aim,38);
   const cam=blend(last.cam,dest,rise);
   const state={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:1,ghost,flatten,softPaper:1,diagram:[lines,opacityLines,edge,edgeOpacity],relief:rise,strokeFade};
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
'''+s[b:]
(d/'scene.js').write_text(s,encoding='utf8')
# Fade the old trajectory in place while the flattened strip curls back.
h=h.replace('uniform vec4 diagram;','uniform vec4 diagram;\nuniform float strokeFade,diagramRelief;').replace('coverage*.97*smoothstep','strokeFade*coverage*.97*smoothstep').replace("selectedStrip diagram'.split","selectedStrip diagram strokeFade diagramRelief'.split").replace('gl.uniform4fv(U.diagram,','gl.uniform1f(U.diagramRelief,s.relief??0);gl.uniform1f(U.strokeFade,s.strokeFade??1);gl.uniform4fv(U.diagram,')
(d/'desk.html').write_text(h,encoding='utf8')
r=(base/'render.cjs').read_text(encoding='utf8');a=r.index('const frames=');b=r.index('const end=',a);r=r[:a]+'''const frames=check?[0,35,80,120,195,246,375,470,640,707,812,962]:Array.from({length:963},(_,k)=>k);
'''+r[b:];(d/'render.cjs').write_text(r.replace('soft.mp4','locality.mp4'),encoding='utf8')
(d/'contact.py').write_text((base/'contact.py').read_text(encoding='utf-8-sig').replace('desk-soft-rim','desk-locality'),encoding='utf8')

