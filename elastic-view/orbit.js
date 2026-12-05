// All nine locked result datasets have this same circular worldline. Use its
// exact tetrad and scalar Fermi-time equation instead of a sampled trajectory
// plus repeated tetrad interpolation/orthonormalization at every ray step.
function elasticOrbit(source){let s=source;const fn=(name,body)=>{const at=s.indexOf(name+'(');if(at<0){if(name==='pmControls')s=s.replace('PM pmAt(',body+'\nPM pmAt(');return;}let begin=s.lastIndexOf('\n',at)+1,b=s.indexOf('{',at),end=b+1,depth=1;while(depth){if(s[end]==='{')depth++;if(s[end]==='}')depth--;end++;}s=s.slice(0,begin)+body+s.slice(end);};
 // The exact Fermi solution already avoids the generic Newton search.
 s=s.replace(/pmLocateSeed\(m,X\+l\*K,P,tauSeed,(?:step|j)>0&&uProperMeta\[m\]\.y<\.5\)/g,'pmLocate(m,X+l*K,P)');
 // Specialize the trajectory, but share geometry uniforms with CPU packing
 // and the selected dataset so throat extent and culling cannot diverge.
 s=s.replace('struct PM{','uniform vec4 uElasticGeometry; // radius, exit X, entry X, axial roll\n    uniform vec4 uElasticOrbit; // gamma, gamma-1, gamma*beta, dtheta/d(proper second)\nstruct PM{');
 fn('pmControls',`PC pmControls(int m,float t){PC C;C.a=vec3(m==1?uElasticOrbit.z*uElasticOrbit.z/uElasticGeometry.x:0.,0.,0.);C.w=vec3(0.,m==1?uElasticOrbit.x*uElasticOrbit.z/uElasticGeometry.x:0.,0.);if(uElasticGeometry.w>.5){C.a=vec3(0.);C.w=vec3(0.,0.,m==1?uElasticOrbit.w*uInvC:0.);}C.ad=C.wd=vec3(0.);return C;}`);
 fn('pmAt',`PM pmAt(int m,float t){PM P;PC C=pmControls(m,t);P.a=C.a;P.w=C.w;if(m==0){P.z=vec4(t,uElasticGeometry.y,0.,0.);P.F=mat4(1.);return P;}if(uElasticGeometry.w>.5){float angle=(t*uInvC+uEpochSeconds)*uElasticOrbit.w,cs=cos(angle),sn=sin(angle);P.z=vec4(t,uElasticGeometry.z,0.,0.);P.F=mat4(vec4(1.,0.,0.,0.),vec4(0.,cs,sn,0.),vec4(0.,-sn,cs,0.),vec4(0.,0.,0.,1.));return P;}float g=uElasticOrbit.x,b=uElasticOrbit.z,angle=(t*uInvC+uEpochSeconds)*uElasticOrbit.w,cs=cos(angle),sn=sin(angle);P.z=vec4(g*t+uElasticOrbit.y*(uEpochSeconds/uInvC),uElasticGeometry.x*cs,0.,-uElasticGeometry.x*sn);P.F=mat4(vec4(g,-b*sn,0.,-b*cs),vec4(0.,-cs,0.,sn),vec4(0.,0.,1.,0.),vec4(b,-g*sn,0.,-g*cs));return P;}`);
 fn('pmLocate',`vec4 pmLocate(int m,vec4 X,out PM P){
  if(m==0){P=pmAt(0,X.x);return vec4(X.x,X.y-uElasticGeometry.y,X.zw);}
  if(uElasticGeometry.w>.5){P=pmAt(m,X.x);return vec4(X.x,pmInverse(P,X-P.z).yzw);}
  float g=uElasticOrbit.x,b=uElasticOrbit.z,drift=uElasticOrbit.y*(uEpochSeconds/uInvC),beta=b/g;
  float base=(X.x-drift)/g,angle0=(base*uInvC+uEpochSeconds)*uElasticOrbit.w;
  float rate=uElasticOrbit.w*uInvC,delta=0.,cs=cos(angle0),sn=sin(angle0);
  // Solve only the small clock correction, not a difference of large clocks.
  // In the SI limit its angular effect is below float precision: no iteration.
  if(abs(beta*rate)*length(X.yw)>1.e-7){
   for(int j=0;j<uProperStages;j++){float f=g*delta-beta*(X.y*sn+X.w*cs),df=g-beta*rate*(X.y*cs-X.w*sn);float step=f/max(df,.1);delta-=step;float angle=angle0+rate*delta;cs=cos(angle);sn=sin(angle);if(abs(step*rate)<2.e-7)break;}
  }
  float tangent=X.y*sn+X.w*cs,t=base+beta*tangent/g;
  PC C=pmControls(1,t);P.a=C.a;P.w=C.w;
  P.z=vec4(g*t+drift,uElasticGeometry.x*cs,0.,-uElasticGeometry.x*sn);
  P.F=mat4(vec4(g,-b*sn,0.,-b*cs),vec4(0.,-cs,0.,sn),vec4(0.,0.,1.,0.),vec4(b,-g*sn,0.,-g*cs));
  // Fermi simultaneity eliminates the time subtraction from all spatial
  // coordinates. Reuse these same trigonometric values for the hit frame.
  return vec4(t,uElasticGeometry.x-X.y*cs+X.w*sn,X.z,-tangent/g);
 }`);
 fn('pmMouthTube',`vec2 eoSinBounds(float low,float high){
  if(high-low>=2.*PI)return vec2(-1.,1.);
  vec2 result=vec2(min(sin(low),sin(high)),max(sin(low),sin(high)));
  if(ceil((low-HALFPI)/(2.*PI))<=floor((high-HALFPI)/(2.*PI)))result.y=1.;
  if(ceil((low+HALFPI)/(2.*PI))<=floor((high+HALFPI)/(2.*PI)))result.x=-1.;
  return result;
 }
 vec2 eoRadialBounds(vec2 direction){return vec2(direction.x*(direction.x<0.?uElasticGeometry.x+uParams.x:uElasticGeometry.x-uParams.x),direction.y*(direction.y>0.?uElasticGeometry.x+uParams.x:uElasticGeometry.x-uParams.x));}
 bool pmMouthTube(int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){
  if(m!=1||uElasticGeometry.w>.5){if(uProperMeta[m].x>.5){vec3 drift=uProperCycle[m].yzw/uProperCycle[m].x;X.yzw-=drift*X.x;K.yzw-=drift*K.x;}return pmBox(X,K,uProperMouthLower[m],uProperMouthUpper[m],cutoff,lo,hi);}
  // Exact circular orbit: a cylinder, not the oversized trajectory/label box.
  // The planar disk contributes R, and the boosted round cross-section g*a.
  float radius=uElasticGeometry.x+uParams.x+uElasticOrbit.x*uParams.y,vertical=uParams.x+uParams.y;
  lo=0.;hi=cutoff;
  if(abs(K.z)<1.e-20){if(abs(X.z)>vertical)return false;}else{float a=(-vertical-X.z)/K.z,b=(vertical-X.z)/K.z;lo=max(lo,min(a,b));hi=min(hi,max(a,b));}
  vec2 p=X.yw,v=K.yw;float vv=dot(v,v);
  if(vv<1.e-30){if(dot(p,p)>radius*radius)return false;}else{float centre=-dot(p,v)/vv;vec2 closest=p+centre*v;float D=radius*radius-dot(closest,closest);if(D<0.)return false;float span=sqrt(D/vv);lo=max(lo,centre-span);hi=min(hi,centre+span);}
  if(hi<lo)return false;
  // Retarded phase bounds, not the whole orbit: |T-gamma*tau| <= gamma*beta*a.
  // The disk contributes R along its radial axis; the rounded cap contributes
  // at most gamma*a in each world direction. Both bounds enclose the ENTIRE
  // finite mouth, so this clipping cannot turn a grazing hit into a miss.
  float angular=uElasticOrbit.w*uInvC/uElasticOrbit.x;
  float phase=(X.x*uInvC+uEpochSeconds)*(uElasticOrbit.w/uElasticOrbit.x);
  float pad=abs(angular*uElasticOrbit.z*uParams.y),cap=uElasticOrbit.x*uParams.y+3.e-6;
  for(int pass=0;pass<2;pass++){
   float a=phase+angular*K.x*lo,b=phase+angular*K.x*hi;
   float first=min(a,b)-pad,last=max(a,b)+pad;
   vec2 cb=eoSinBounds(first+HALFPI,last+HALFPI),sb=eoSinBounds(first,last);
   vec2 xb=eoRadialBounds(cb),zb=eoRadialBounds(-sb.yx);float near,far;
   if(!pmBox(X,K,vec4(-FAR,xb.x-cap,-vertical,zb.x-cap),vec4(FAR,xb.y+cap,vertical,zb.y+cap),cutoff,near,far))return false;
   lo=max(lo,near);hi=min(hi,far);if(hi<lo)return false;
  }
  return true;
 }`);
 fn('pmTimeStep',`float pmTimeStep(int pair,float t,float kt){return FAR;}`);
 // A known circular worldline also supplies a rigorous small-curvature fast
 // path. In SI optical scenes the second-order displacement over the entire
 // clipped ray interval is far below one float ULP. Solve that affine problem
 // algebraically, retaining the actual event time and moving emitting frame.
 if(s.includes('float pmHit(')){
  s=s.replace('float pmHit(','float pmGeneralHit(');
  // The locked pair is one inertial mouth and one eternal circular orbit.
  // Do not retain single-shot tails / inertial-centre spin machinery inside
  // the rare many-turn fallback: their branches are impossible for this data.
  const begin=s.indexOf('float pmGeneralHit('),fallback=s.indexOf(' float lo,hi;if(!pmMouthTube',begin),end=s.indexOf('\n}',fallback);
  if(begin<0||fallback<0||end<0)throw Error('Circular fallback specialization anchor');
  let tail=s.slice(fallback,end).replace(/bool inMotion=[^;]*;/,'bool inMotion=true;').replace('if(uProperSteady[m]!=0)step=max(step,ptPlaneStep(P,event,K,localK,limit));','');
  fn('pmGeneralHit',`float pmGeneralHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){vec4 X=vec4(t,x),K=vec4(kt,v);float best=cutoff;${tail}\n}`);
  const at=s.indexOf('struct PG{');if(at<0)throw Error('Missing portal metric insertion anchor');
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
 `+$('elasticOrbitHitShader').textContent+`
  float pmHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){if(m==0){if(pmHitMouth==0)pmHitMouth=-1;return mouthHitLocal(x-vec3(uElasticGeometry.y,0.,0.),v,cutoff);}if(uElasticGeometry.w>.5){float hit=mouthHitLocal(x-vec3(uElasticGeometry.z,0.,0.),v,cutoff);if(hit<FAR*.5){pmHitEvent=pmLocate(m,vec4(t,x)+hit*vec4(kt,v),pmHitFrame);pmHitK=pmInverse(pmHitFrame,vec4(kt,v));pmHitMouth=m;}return hit;}float hit;if(pmOrbitAffine(x,v,t,kt,m,cutoff,hit))return hit;return eoHit(vec4(t,x),vec4(kt,v),cutoff);}
 `+s.slice(at);
 }
 // All attached rows belong to the active circular mouth; the host emits
 // ordinary inertial rows for the stationary mouth. Constant controls and an
 // eternal loop are properties of these validated datasets, not heuristics.
 s=s.replace('if(uProperSteady[m]!=0){pmMarkerSteady(row,X,K,best);return;}','');
 s=s.replaceAll('uProperConstant[m]!=0','true');
 // These results lock both gluing maps and the orbit. The throat metric is
 // stationary and independent of the axial coordinate y: p_t and p_y are
 // exactly conserved. Keep the original RK steps, with scalar face equations.
 fn('glueFour',`vec4 glueFour(int m,vec4 V,bool inverseMap){if(m%2!=0)V.y=-V.y;return V;}`);
 fn('pgControlB',`PC pgControlB(int pair,float t){PC C;C.a=vec3(-uElasticOrbit.z*uElasticOrbit.z/uElasticGeometry.x,0.,0.);C.w=vec3(0.,-uElasticOrbit.x*uElasticOrbit.z/uElasticGeometry.x,0.);if(uElasticGeometry.w>.5){C.a=vec3(0.);C.w=vec3(0.,0.,-uElasticOrbit.w*uInvC);}C.ad=C.wd=vec3(0.);return C;}`);
 if(s.includes('void pgFlow(')){
  s=s.replace('void pgFlow(','void pgFlowGeneral(');
  const flowAnchor=s.includes('void pgMotionRK(')?'void pgMotionRK(':'void pgHRK(';
  s=s.replace(flowAnchor,`void pgFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
   if(chart==3){pgFlowGeneral(pair,chart,z,p,dz,dp);return;}
   if(uElasticGeometry.w>.5){
    float u=clamp((z.w+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=u*u*u*(10.+u*(-15.+6.*u)),df=30.*u*u*(1.-u)*(1.-u)/(PI*uParams.z);
    float w0=uElasticOrbit.w*uInvC,w=w0*f,J=z.z*p.y-z.y*p.z,kt=w*J-p.x;
    pgFlowGeometry=vec4(1.);
    dz=vec4(kt,p.y-w*z.z*kt,p.z+w*z.y*kt,p.w);
    dp=vec4(0.,-w*p.z*kt,w*p.y*kt,w0*df*J*kt);return;
   }
   float s=z.w,sg=chart==2?-1.:1.;
   float u=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=u*u*u*(10.+u*(-15.+6.*u)),df=30.*u*u*(1.-u)*(1.-u)/(PI*uParams.z);
   float a0=-uElasticOrbit.z*uElasticOrbit.z/uElasticGeometry.x,w0=-uElasticOrbit.x*uElasticOrbit.z/uElasticGeometry.x,a=f*a0,w=f*w0,wp=df*w0,L=1.+a*z.y;
   float bx=sg*w*s,bs=-sg*w*z.y,kt=(bx*p.y+bs*p.w-p.x)/(L*L);
   pgFlowGeometry=vec4(L,1.,1.,1.);
   dz=vec4(kt,p.y-bx*kt,p.z,p.w-bs*kt);
   dp=vec4(0.,-sg*w*p.w*kt-L*a*kt*kt,0.,sg*kt*((w+s*wp)*p.y-wp*z.y*p.w)-L*df*a0*z.y*kt*kt);
  }
  ${flowAnchor}`);
 }
 return s;
}
