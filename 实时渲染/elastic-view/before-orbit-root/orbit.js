// All nine locked result datasets have this same circular worldline. Use its
// exact tetrad and scalar Fermi-time equation instead of a sampled trajectory
// plus repeated tetrad interpolation/orthonormalization at every ray step.
function elasticOrbit(source){let s=source;const fn=(name,body)=>{const at=s.indexOf(name+'(');if(at<0){if(name==='pmControls')s=s.replace('PM pmAt(',body+'\nPM pmAt(');return;}let begin=s.lastIndexOf('\n',at)+1,b=s.indexOf('{',at),end=b+1,depth=1;while(depth){if(s[end]==='{')depth++;if(s[end]==='}')depth--;end++;}s=s.slice(0,begin)+body+s.slice(end);};
 // Geometry is checked by elasticCheckScene and locked for all saved results.
 // Constant folding removes unreachable zero-thickness and singular-limit code.
 s=s.replace('uniform vec3 uParams;','const vec3 uParams=vec3(2.,.3,.12);');
 s=s.replace('struct PM{','uniform vec4 uElasticOrbit; // gamma, gamma-1, gamma*beta, dtheta/d(proper second)\nstruct PM{');
 fn('pmControls',`PC pmControls(int m,float t){PC C;C.a=vec3(m==1?uElasticOrbit.z*uElasticOrbit.z/3.:0.,0.,0.);C.w=vec3(0.,m==1?uElasticOrbit.x*uElasticOrbit.z/3.:0.,0.);C.ad=C.wd=vec3(0.);return C;}`);
 fn('pmAt',`PM pmAt(int m,float t){PM P;PC C=pmControls(m,t);P.a=C.a;P.w=C.w;if(m==0){P.z=vec4(t,-10.,0.,0.);P.F=mat4(1.);return P;}float g=uElasticOrbit.x,b=uElasticOrbit.z,angle=(t*uInvC+uEpochSeconds)*uElasticOrbit.w,cs=cos(angle),sn=sin(angle);P.z=vec4(g*t+uElasticOrbit.y*(uEpochSeconds/uInvC),3.*cs,0.,-3.*sn);P.F=mat4(vec4(g,-b*sn,0.,-b*cs),vec4(0.,-cs,0.,sn),vec4(0.,0.,1.,0.),vec4(b,-g*sn,0.,-g*cs));return P;}`);
 fn('pmLocate',`vec4 pmLocate(int m,vec4 X,out PM P){
  if(m==0){P=pmAt(0,X.x);return vec4(X.x,X.y+10.,X.zw);}
  float g=uElasticOrbit.x,b=uElasticOrbit.z,drift=uElasticOrbit.y*(uEpochSeconds/uInvC),beta=b/g;
  float base=(X.x-drift)/g,angle0=(base*uInvC+uEpochSeconds)*uElasticOrbit.w;
  float rate=uElasticOrbit.w*uInvC,delta=0.,cs=cos(angle0),sn=sin(angle0);
  // Solve only the small clock correction, not a difference of large clocks.
  // In the SI limit its angular effect is below float precision: no iteration.
  if(abs(beta*rate)*length(X.yw)>1.e-7){
   for(int j=0;j<4;j++){float f=g*delta-beta*(X.y*sn+X.w*cs),df=g-beta*rate*(X.y*cs-X.w*sn);float step=f/max(df,.1);delta-=step;float angle=angle0+rate*delta;cs=cos(angle);sn=sin(angle);if(abs(step*rate)<2.e-7)break;}
  }
  float tangent=X.y*sn+X.w*cs,t=base+beta*tangent/g;
  PC C=pmControls(1,t);P.a=C.a;P.w=C.w;
  P.z=vec4(g*t+drift,3.*cs,0.,-3.*sn);
  P.F=mat4(vec4(g,-b*sn,0.,-b*cs),vec4(0.,-cs,0.,sn),vec4(0.,0.,1.,0.),vec4(b,-g*sn,0.,-g*cs));
  // Fermi simultaneity eliminates the time subtraction from all spatial
  // coordinates. Reuse these same trigonometric values for the hit frame.
  return vec4(t,3.-X.y*cs+X.w*sn,X.z,-tangent/g);
 }`);
 fn('pmMouthTube',`bool pmMouthTube(int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){
  if(m!=1)return pmTube(m,X,K,cutoff,lo,hi);
  // Exact circular orbit: a cylinder, not the oversized trajectory/label box.
  // The planar disk contributes R, and the boosted round cross-section g*a.
  float radius=3.+uParams.x+uElasticOrbit.x*uParams.y,vertical=uParams.x+uParams.y;
  lo=0.;hi=cutoff;
  if(abs(K.z)<1.e-20){if(abs(X.z)>vertical)return false;}else{float a=(-vertical-X.z)/K.z,b=(vertical-X.z)/K.z;lo=max(lo,min(a,b));hi=min(hi,max(a,b));}
  vec2 p=X.yw,v=K.yw;float vv=dot(v,v);
  if(vv<1.e-30){if(dot(p,p)>radius*radius)return false;}else{float centre=-dot(p,v)/vv;vec2 closest=p+centre*v;float D=radius*radius-dot(closest,closest);if(D<0.)return false;float span=sqrt(D/vv);lo=max(lo,centre-span);hi=min(hi,centre+span);}
  return hi>=lo;
 }`);
 fn('pmTimeStep',`float pmTimeStep(int pair,float t,float kt){return FAR;}`);
 // A known circular worldline also supplies a rigorous small-curvature fast
 // path. In SI optical scenes the second-order displacement over the entire
 // clipped ray interval is far below one float ULP. Solve that affine problem
 // algebraically, retaining the actual event time and moving emitting frame.
 if(s.includes('float pmHit(')){
  s=s.replace('float pmHit(','float pmGeneralHit(');
  const at=s.indexOf('struct PB{');
  s=s.slice(0,at)+`bool pmOrbitAffine(vec3 x,vec3 v,float t,float kt,int m,float cutoff,out float result){
   result=FAR;if(m!=1||uElasticOrbit.z>1.e-5)return false;
   vec4 X=vec4(t,x),K=vec4(kt,v);float lo,hi;
   if(!pmMouthTube(m,X,K,cutoff,lo,hi))return true;
   PM P;vec4 event=pmLocate(m,X+lo*K,P),localK=pmCoordinateK(P,event.yzw,K),rest=pmInverse(P,K);
   float span=hi-lo,E=length(rest),A=length(P.a),W=length(P.w);
   float Q=2.*(length(event.yzw)+E*span+uParams.x+uParams.y),L=1.-A*Q;
   if(L<.75||W*Q>.25||A*E*span>.1*L)return false;
   float e=1.125*E,V=e*(1.+W*Q/L),ts=e/L,tt=ts*(2.*A*V+A*W*Q*ts)/L;
   float M=(A*(1.+A*Q)+W*W*Q)*ts*ts+2.*W*V*ts+W*Q*tt;
   if(.5*M*span*span>1.e-8*(uParams.x+uParams.y))return false;
   if(pmHitMouth==m)pmHitMouth=-1;
   float previousUnresolved=mouthUnresolvedDistance;mouthUnresolvedDistance=FAR;
   float hit=mouthHitLocal(event.yzw,localK.yzw,span);
   mouthUnresolvedDistance=min(previousUnresolved,lo+mouthUnresolvedDistance);
   if(hit>=FAR*.5)return true;
   hit+=lo;pmHitEvent=pmLocate(m,X+hit*K,pmHitFrame);pmHitK=pmInverse(pmHitFrame,K);pmHitMouth=m;
   result=hit;return true;
  }
  float pmHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){float hit;if(pmOrbitAffine(x,v,t,kt,m,cutoff,hit))return hit;return pmGeneralHit(x,v,t,kt,m,cutoff);}
 `+s.slice(at);
 }
 // These results lock both gluing maps and the orbit. The throat metric is
 // stationary and independent of the axial coordinate y: p_t and p_y are
 // exactly conserved. Keep the original RK steps, with scalar face equations.
 fn('glueFour',`vec4 glueFour(int m,vec4 V,bool inverseMap){if(m%2!=0)V.y=-V.y;return V;}`);
 fn('pgControlB',`PC pgControlB(int pair,float t){PC C;C.a=vec3(-uElasticOrbit.z*uElasticOrbit.z/3.,0.,0.);C.w=vec3(0.,-uElasticOrbit.x*uElasticOrbit.z/3.,0.);C.ad=C.wd=vec3(0.);return C;}`);
 if(s.includes('void pgFlow(')){
  s=s.replace('void pgFlow(','void pgFlowGeneral(');
  s=s.replace('void pgHRK(',`void pgFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
   if(chart==3){pgFlowGeneral(pair,chart,z,p,dz,dp);return;}
   float s=z.w,S=sin(s/uParams.z),C=cos(s/uParams.z),b=uParams.y-uParams.z*C,sg=chart==2?-1.:1.;
   float u=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=u*u*u*(10.+u*(-15.+6.*u)),df=30.*u*u*(1.-u)*(1.-u)/(PI*uParams.z);
   float a0=-uElasticOrbit.z*uElasticOrbit.z/3.,w0=-uElasticOrbit.x*uElasticOrbit.z/3.,a=f*a0,w=f*w0,wp=df*w0,L=1.+a*z.y;
   float bx=w*sg*b,bs=-sg*S*w*z.y,N2=max(L*L-w*w*z.y*z.y*C*C,1.e-12),kt=(bx*p.y+bs*p.w-p.x)/N2,vx=p.y-bx*kt,vs=p.w-bs*kt,Kz=-w*z.y*kt+sg*S*vs;
   dz=vec4(kt,vx,p.z,vs);
   dp=vec4(0.,-kt*w*Kz-L*a*kt*kt,0.,kt*(p.y*(w*sg*S+wp*sg*b)-Kz*wp*z.y)-L*kt*kt*df*a0*z.y-kt*w*z.y*sg*(C/uParams.z)*vs);
  }
  void pgHRK(`);
 }
 return s;
}
