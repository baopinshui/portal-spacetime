from pathlib import Path
import re
d=Path('tmp/w-sweep');s=(d/'v33.frag').read_text('utf8')
pre=s[:s.index('uniform sampler2D nodes,tri,art;')]
desk=s[s.index('uniform sampler2D nodes,tri,art;'):s.index('void main(){',s.index('uniform sampler2D nodes,tri,art;'))]
a=pre.index('PM portalFrame;vec4 local,tangent;pmHitData')
b=pre.index('vec4 X=glueFour',a)
pre=pre[:a]+'''vec4 local=mouthLocalEvent(m,vec4(rayTime,q)), tangent=mouthLocalFour(m,vec4(rayDT,v));'''+pre[b:]
a=pre.index('PM portalFrame=pmAt(m,rayTime);');b=pre.index('  float speed=length(K.yzw);',a)
pre=pre[:a]+'''vec4 X=vec4(rayTime,center(m))+mouthWorldFour(m,glueFour(m,vec4(0.,x),false)),K=mouthWorldFour(m,glueFour(m,vec4(rayDT,w),false));\n'''+pre[b:]
main='''
void main(){
 vec2 pixel=(2.*gl_FragCoord.xy-uResolution)/uResolution.x;
 vec3 v=normalize(uCamForward.yzw+uTanHalfFov*(pixel.x*uCamRight.yzw+pixel.y*uCamUp.yzw)),q=uCamQ;
 float time=0.,kt=-1.,scale=1.,L=HALFPI*uParams.z;int chart=0;rayPair=0;
 for(int iter=0;iter<uBudget;iter++){
  if(chart==0){
   float best=FAR;int m=0;
   for(int j=0;j<2;j++){float hit=mouthHit(q,v,time,kt,j,best);if(hit<best){m=j;best=hit;}}
   if(best>FAR*.5){if(iter==0)discard;outColor=vec4(deskColor(q,v),1.);return;}
   q+=v*best;time+=kt*best;
   if(iter==0){
    if(m!=selectedMouth)discard;vec3 lp=transpose(basis(m))*(q-center(m));
    if(mod(atan(lp.y,lp.x)+2.*PI,PI)>PI*sweepPart||q.z>cutHeight)discard;
   }
   externalToThroat4(chart,q,v,time,kt,scale,m);
  }else if(chart==3){
   vec3 sc=pgStaticScale(q),kc=v/sc;
   if(abs(q.x)>=L-2.e-5*uParams.z&&q.x*kc.x>0.){q.x=sign(q.x)*L;throatToExternal4(chart,q,v,time,kt,scale,q.x>0.?1:0);continue;}
   if(abs(q.y)>=HALFPI-2.e-6&&q.y*kc.y>0.){rimToFace(chart,q,v,sign(q.y));continue;}
   vec3 Q,V;float dt;int steps;pgStaticTransit(q,v,kt,uBudget-iter,Q,V,dt,steps);
   q=Q;v=normalize(V);time+=kt*dt;iter+=steps-1;
  }else{
   float faceExit=abs(v.z)>1.e-12?max(((v.z>0.?L:-L)-q.z)/v.z,0.):FAR;
   float aa=dot(v.xy,v.xy),bb=dot(q.xy,v.xy),cc=min(dot(q.xy,q.xy)-uParams.x*uParams.x,0.);
   float tr=aa>1.e-20?max((-bb+sqrt(max(bb*bb-aa*cc,0.)))/aa,0.):FAR;
   float dt=min(faceExit,tr);q+=v*dt;time+=kt*dt;
   if(faceExit<=tr)throatToExternal4(chart,q,v,time,kt,scale,v.z>0.?1:0);
   else faceToRim(chart,q,v);
  }
 }
 outColor=vec4(1.,0.,1.,1.);
}
'''
# Pick the release helpers transitively and keep their source order.
funcs={}
for m in re.finditer(r'(?m)^(?:void|float|int|bool|vec[234]|mat[234])\s+(\w+)\s*\([^;{}]*?\)\s*\{',pre):
 n=m.group(1);i=m.end();level=1
 while level:
  level+=(pre[i]=='{')-(pre[i]=='}');i+=1
 funcs[n]=(m.start(),pre[m.start():i])
used=set()
def collect(body):
 for n in re.findall(r'\b(\w+)\s*\(',body):
  if n in funcs and n not in used:
   used.add(n);collect(funcs[n][1])
collect(main)
header=pre[:pre.index('bool finite1')]+'''
uniform vec3 uVelocities[16];uniform float uClocks[16];
float mouthUnresolvedDistance=FAR;
const int uCurveQuery=0;
'''
parts=sorted(funcs[n] for n in used)
(d/'v33.frag').write_text(header+'\n'.join(v for _,v in parts)+desk+main,'utf8')
