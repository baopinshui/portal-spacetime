// Direct Hamilton equations in canonical momenta. No Christoffel tensor, no
// numerical metric derivatives, and separate face / rim algebra.
uniform int uProperMotionBits[8];
// The final flow evaluation already knows lapse and spatial scales. Its
// consumer uses these four scalars; intermediate stage stores are dead.
vec4 pgFlowGeometry;
vec4 pgMomentum(PG G,vec4 k){vec3 p=G.sc*G.sc*(k.yzw+G.beta*k.x);return vec4(-G.N*G.N*k.x+dot(G.beta,p),p);}
vec4 pgRaise(PG G,vec4 p){float t=(dot(G.beta,p.yzw)-p.x)/(G.N*G.N);return vec4(t,p.yzw/(G.sc*G.sc)-G.beta*t);}
void pgFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
 if(uProperPairs[pair]==0){pgFlowGeometry=vec4(1.);dp=vec4(0.);dz=vec4(-p.x,p.yzw);if(chart==3){float S=sin(z.y/uParams.z),b=uParams.y-uParams.z*cos(z.y/uParams.z),cb=cos(z.z),A=uParams.x+b*cb;pgFlowGeometry.zw=abs(vec2(b,A));dz.zw/=vec2(b*b,A*A);dp.y=b*S*dz.z*dz.z+A*S*cb*dz.w*dz.w;dp.z=-A*b*sin(z.z)*dz.w*dz.w;}return;}
 bool rim=chart==3,accelerated=(uProperMotionBits[pair]&1)!=0,rotating=(uProperMotionBits[pair]&2)!=0;float s=rim?z.y:z.w,sg=chart==2?-1.:1.,x=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)/(PI*uParams.z);
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),ad=mix(A.ad,B.ad,f),wd=mix(A.wd,B.wd,f),da=(B.a-A.a)*df,dw=(B.w-A.w)*df;
 // The face has constant spatial scale and zeta=d(rho). No embedding
 // trigonometry, square-root lapse or second spatial derivatives are needed.
 if(!rim){vec3 rho=vec3(z.yz,sg*s),beta=vec3(0.);if(rotating){vec3 W=cross(w,rho);beta=vec3(W.xy,sg*W.z);}float N=accelerated?1.+dot(a,rho):1.,kt=(dot(beta,p.yzw)-p.x)/(N*N);pgFlowGeometry=vec4(N,1.,1.,1.);dz=vec4(kt,p.yzw-beta*kt);dp=vec4(0.);
  if(rotating){vec3 K=vec3(p.yz,sg*p.w);dp.x=kt*dot(K,cross(wd,rho));dp.yzw=kt*vec3(dot(K,cross(w,vec3(1.,0.,0.))),dot(K,cross(w,vec3(0.,1.,0.))),dot(K,cross(w,vec3(0.,0.,sg))+cross(dw,rho)));}
  if(accelerated)dp-=N*kt*kt*vec4(dot(ad,rho),a.xy,sg*a.z+dot(da,rho));return;
 }
 // Resolve controls into the cylindrical basis once. Differentiate the
 // scalar shift directly, cancelling the scale derivatives algebraically.
 float S=sin(s/uParams.z),C=cos(s/uParams.z),b=uParams.y-uParams.z*C,dd=C/uParams.z,cb=cos(z.z),sb=sin(z.z),r=uParams.x+b*cb;
 vec2 er=vec2(cos(z.w),sin(z.w)),ef=vec2(-er.y,er.x);
 float wr=dot(w.xy,er),wf=dot(w.xy,ef),ar=dot(a.xy,er),T=s*sb,rs=S*cb;
 float F0=rs*T-sb*r,F1=-(sb*T+rs*r)/b,F2=T/r;
 vec3 beta=rotating?vec3(wf*F0,wf*F1,w.z-wr*F2):vec3(0.),K=p.yzw/vec3(1.,b*b,r*r);
 float N=accelerated?1.+ar*r+a.z*T:1.,kt=(dot(beta,p.yzw)-p.x)/(N*N),lapse=N*kt*kt;
 pgFlowGeometry=vec4(N,1.,abs(b),abs(r));
 dz=vec4(kt,K-beta*kt);
 dp=vec4(0.,b*S*K.y*K.y+r*rs*K.z*K.z,-r*b*sb*K.z*K.z,0.);
 if(rotating){
 float wtf=dot(wd.xy,ef),wtr=dot(wd.xy,er);
 dp.x=kt*dot(p.yzw,vec3(wtf*F0,wtf*F1,wd.z-wtr*F2));
 float wsf=dot(dw.xy,ef),wsr=dot(dw.xy,er);
 vec3 bs=vec3(wsf*F0+wf*dd*cb*T,wsf*F1-wf*(sb*sb+dd*cb*r+rs*rs+F1*S)/b,dw.z-wsr*F2-wr*(sb-F2*rs)/r);
 dp.y+=kt*dot(p.yzw,bs);
 vec3 bb=vec3(wf*(S*s*(cb*cb-sb*sb)-cb*r+b*sb*sb),-wf*(2.*s*sb*cb-S*sb*r-rs*b*sb)/b,-wr*(s*cb+F2*b*sb)/r);
 dp.z+=kt*dot(p.yzw,bb);
 dp.w=kt*dot(p.yzw,vec3(-wr*F0,-wr*F1,-wf*F2));
 }
 if(accelerated)dp-=lapse*vec4(dot(ad.xy,er)*r+ad.z*T,ar*rs+a.z*sb+dot(da.xy,er)*r+da.z*T,-ar*b*sb+a.z*s*cb,dot(a.xy,ef)*r);
}

void pgHRK(int pair,int chart,vec4 z,vec4 p,inout float h,out vec4 Z,out vec4 P,out vec4 meanK){vec4 sumX=vec4(0.),sumP=vec4(0.),prevX=vec4(0.),prevP=vec4(0.);for(int stage=0;stage<uProperStages;stage++){float x=stage==0?0.:stage==3?1.:.5,weight=stage==0||stage==3?1.:2.;vec4 dx,dp;pgFlow(pair,chart,z+h*x*prevX,p+h*x*prevP,dx,dp);if(stage==0&&uParams.z<.01*uParams.x)h=min(h,.15*sqrt(uParams.z/max(dot(abs(dp),vec4(1.)),1.e-30)));sumX+=weight*dx;sumP+=weight*dp;prevX=dx;prevP=dp;}meanK=sumX/6.;Z=z+h*meanK;P=p+h*sumP/6.;}

float pgConservedEnergy=0.;bool pgHasEnergy=false;
bool pgConstrain(PG G,int si,vec4 p,float causal,out vec4 K){
 vec3 scaled=p.yzw/G.sc;vec2 pt;int n=0;float shift=0.;for(int j=0;j<3;j++)if(j!=si){pt[n++]=scaled[j];shift+=G.beta[j]*p[j+1];}
 float lead=max(abs(pt.x),abs(pt.y)),small=min(abs(pt.x),abs(pt.y)),C=G.L*G.L-G.normalW*G.normalW;
 float base=(abs(p.x)-G.L*lead)*(abs(p.x)+G.L*lead)+causal*G.L*G.L-G.L*G.L*small*small;
 float a=G.normalW*G.normalW*(dot(pt,pt)-causal),b=-2.*p.x*shift,c=shift*shift,D=base+a+b+c,tol=8.e-7*(p.x*p.x+G.L*G.L*(dot(pt,pt)+abs(causal))+abs(a)+abs(b)+abs(c));
 // Near a turning point D is obtained from O(1) momenta. Its error bound
 // must include those input terms, not just the already-cancelled result.
 // Otherwise halving the step cannot remove a pre-existing float-roundoff
 // residual and the solver rejects the same root indefinitely.
 if(D< -tol)return false;vec4 old=pgRaise(G,p);float normal=sign(old[si+1])*sqrt(max(0.,D))/G.N,t=(-p.x+shift+G.beta[si]*normal)/C;K=vec4(t,p.yzw/(G.sc*G.sc)-G.beta*t);K[si+1]=normal;return true;
}
