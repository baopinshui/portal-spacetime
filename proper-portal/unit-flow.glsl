// Thickness-normalized transport: sigma=s/h, xi=lambda/h. Time and face
// coordinates remain in world units; on the rim store pb/h rather than pb.
// This is an exact change of variables, not the zero-thickness limit.
// All normal-control 1/h factors are cancelled here, before float arithmetic.
vec4 pgUnitGeometry;
bool pgUnitInside(int chart,vec4 z){return chart==3?(abs(z.y)<=HALFPI&&abs(z.z)<=HALFPI):(abs(z.w)<=HALFPI&&dot(z.yz,z.yz)<=uParams.x*uParams.x);}
vec4 pgUnitDecode(int chart,vec4 z){z[chart==3?1:3]*=uParams.z;return z;}
// The past-null mass shell fixes N*k^t = -|p_spatial| in the Eulerian
// frame at every stage, including in time-dependent fields and at a light surface.
void pgUnitFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
 bool rim=chart==3,accelerated=(uProperMotionBits[pair]&1)!=0,rotating=(uProperMotionBits[pair]&2)!=0;
 float h=uParams.z,sigma=rim?z.y:z.w,s=h*sigma,sg=chart==2?-1.:1.,x=clamp((sigma+HALFPI)/PI,0.,1.);
 float f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)/PI;
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);
 vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),ad=mix(A.ad,B.ad,f),wd=mix(A.wd,B.wd,f),da=(B.a-A.a)*df,dw=(B.w-A.w)*df;
 if(!rim){
  vec3 rho=vec3(z.yz,sg*s),beta=vec3(0.);if(rotating){vec3 W=cross(w,rho);beta=vec3(W.xy,sg*W.z);}
  float N=accelerated?1.+dot(a,rho):1.,kt=uRayMix==0.?-length(p.yzw)/N:(dot(beta,p.yzw)-p.x)/(N*N);
  pgUnitGeometry=vec4(N,1.,1.,1.);dz=vec4(h*kt,h*(p.yz-beta.xy*kt),p.w-beta.z*kt);dp=vec4(0.);
  if(rotating){vec3 K=vec3(p.yz,sg*p.w);dp.x=h*kt*dot(K,cross(wd,rho));dp.yzw=kt*vec3(h*dot(K,cross(w,vec3(1.,0.,0.))),h*dot(K,cross(w,vec3(0.,1.,0.))),dot(K,cross(w,vec3(0.,0.,h*sg))+cross(dw,rho)));}
  if(accelerated)dp-=N*kt*kt*vec4(h*dot(ad,rho),h*a.xy,h*sg*a.z+dot(da,rho));return;
 }
 float S=sin(sigma),C=cos(sigma),b=uParams.y/h-C,cb=cos(z.z),sb=sin(z.z),r=uParams.x+h*b*cb;
 vec2 er=vec2(cos(z.w),sin(z.w)),ef=vec2(-er.y,er.x);
 float wr=dot(w.xy,er),wf=dot(w.xy,ef),ar=dot(a.xy,er),T=s*sb,rs=S*cb;
 float F0=rs*T-sb*r,F1=-(sb*T+rs*r)/b,F2=T/r;
 vec3 beta=rotating?vec3(wf*F0,wf*F1,w.z-wr*F2):vec3(0.),K=p.yzw/vec3(1.,b*b,r*r);
 float N=accelerated?1.+ar*r+a.z*T:1.,kt=uRayMix==0.?-length(p.yzw/vec3(1.,b,r))/N:(dot(beta,p.yzw)-p.x)/(N*N),lapse=N*kt*kt;
 pgUnitGeometry=vec4(N,1.,b,r);
 dz=vec4(h*kt,K.xy-beta.xy*kt,h*(K.z-beta.z*kt));
 dp=vec4(0.,b*S*K.y*K.y+h*r*rs*K.z*K.z,-h*r*b*sb*K.z*K.z,0.);
 if(rotating){
  float wtf=dot(wd.xy,ef),wtr=dot(wd.xy,er);
  dp.x=h*kt*dot(p.yzw,vec3(wtf*F0,wtf*F1,wd.z-wtr*F2));
  float wsf=dot(dw.xy,ef),wsr=dot(dw.xy,er);
  vec3 bs=vec3(wsf*F0+wf*C*cb*T,wsf*F1-wf*(h*sb*sb+C*cb*r+h*rs*rs+F1*S)/b,dw.z-wsr*F2-h*wr*(sb-F2*rs)/r);
  dp.y+=kt*dot(p.yzw,bs);
  vec3 bb=vec3(wf*(S*s*(cb*cb-sb*sb)-cb*r+h*b*sb*sb),-wf*(2.*s*sb*cb-S*sb*r-h*rs*b*sb)/b,-wr*(s*cb+h*F2*b*sb)/r);
  dp.z+=kt*dot(p.yzw,bb);
  dp.w=h*kt*dot(p.yzw,vec3(-wr*F0,-wr*F1,-wf*F2));
 }
 if(accelerated)dp-=lapse*vec4(h*(dot(ad.xy,er)*r+ad.z*T),h*(ar*rs+a.z*sb)+dot(da.xy,er)*r+da.z*T,-h*ar*b*sb+a.z*s*cb,h*dot(a.xy,ef)*r);
}
