// Analytic zero-thickness scattering at an interior point of the disk.
// Tangential canonical momenta (p_tau,p_u,p_v) survive the thin-layer limit.
float ptDiscriminant(float L,vec3 W,float pt,vec2 p,float m2){float q=pt-dot(W.xy,p);return q*q-(L*L-W.z*W.z)*m2;}
bool ptCross(inout vec3 x,inout vec3 v,inout float time,inout float kt,inout float scale,int m){
 PM frame;vec4 worldEvent=vec4(time,x),worldK=vec4(kt,v),event,tangent;pmHitData(m,worldEvent,worldK,frame,event,tangent);vec4 K=glueFour(m,tangent,true);vec3 y=glueFour(m,event,true).yzw;y.z=0.;int pair=m/2,side=m%2,targetSide=1-side;PC A=pmControls(2*pair,event.x),B=pgControlB(pair,event.x);float LA=1.+dot(A.a,y),LB=1.+dot(B.a,y);vec3 WA=cross(A.w,y),WB=cross(B.w,y);
 if(abs(length(y.xy)-uParams.x)<2.e-6*max(1.,uParams.x)){
  vec2 er=normalize(y.xy),ep=vec2(-er.y,er.x);vec4 rotated=vec4(K.x,dot(K.yz,er),dot(K.yz,ep),K.w);vec3 aw=vec3(dot(WA.xy,er),dot(WA.xy,ep),WA.z),bw=vec3(dot(WB.xy,er),dot(WB.xy,ep),WB.z);
  if(!prScatter(vec2(LA,LB),aw,bw,rotated,side,targetSide))return false;K=vec4(rotated.x,er*rotated.y+ep*rotated.z,rotated.w);
 }else{
  WA.z=-WA.z;if(side==0)K.w=-K.w;A.w.xy=-A.w.xy;
  float L=side==1?LB:LA;vec3 W=side==1?WB:WA;float pt=-L*K.x+dot(W,K.yzw),m2=K.x*K.x-K.w*K.w,rel=K.w-W.z*K.x/L;
  if(rel==0.)return false;
  float dL=LB-LA,dQ=-dot((WB-WA).xy,K.yz),Qin=pt-dot(W.xy,K.yz),entry=(L*K.w-W.z*K.x)*(L*K.w-W.z*K.x),a=dQ*dQ-m2*(dL*dL-(WB.z-WA.z)*(WB.z-WA.z)),be=2.*Qin*dQ-2.*m2*(L*dL-W.z*(WB.z-WA.z)),b=be-2.*a*float(side),c=entry-b*float(side)-a*float(side);
  float vertex=a>0.?clamp(-b/(2.*a),0.,1.):0.,d0=side==0?entry:entry-be+a,d1=side==1?entry:entry+be+a,minimum=min(min(d0,d1),(a*vertex+b)*vertex+c),error=8.e-7*max(max(abs(a),abs(b)),max(abs(c),entry));
  bool reflect=minimum<0.;
  if(abs(minimum)<=error){vec3 axis=length(A.w)>0.?A.w:B.w;float mag=length(axis);bool axial=uProperSteady[2*pair]!=0&&uProperSteady[2*pair+1]!=0&&mag>0.&&abs(axis.z)<1.e-6*mag&&dot(A.w,B.w)<=0.&&length(cross(A.w,B.w))<1.e-6*mag*mag&&abs(K.w)<1.e-6*length(K)&&abs(axis.x*K.z-axis.y*K.y)<1.e-6*mag*length(K);if(axial)return false;if(!pfResolve(m,worldEvent,worldK,targetSide))return false;reflect=targetSide==side;}else targetSide=reflect?side:1-side;
  L=targetSide==1?LB:LA;W=targetSide==1?WB:WA;float Q=pt-dot(W.xy,K.yz),C=L*L-W.z*W.z,D=targetSide==side?entry:targetSide==0?d0:d1,root=abs(D)<=error&&abs(minimum)<=error?0.:sqrt(max(0.,D)),sg=(reflect?-1.:1.)*sign(rel);if(targetSide!=side&&abs(D)<=error&&uProperPlanar[2*pair+targetSide]!=0)ptContact=2*pair+targetSide;K=vec4((-L*Q+sg*W.z*root)/C,K.yz,(-W.z*Q+sg*L*root)/C);if(targetSide==0)K.w=-K.w;
 }
 int target=2*pair+targetSide;PM outFrame=pmAt(target,event.x);vec4 X=outFrame.z+outFrame.F*vec4(0.,glueFour(target,vec4(0.,y),false).yzw);K=outFrame.F*glueFour(target,K,false);float speed=length(K.yzw);if(!(speed>0.))return false;x=X.yzw;time=X.x;v=K.yzw/speed;kt=K.x/speed;scale*=speed;return true;
}
