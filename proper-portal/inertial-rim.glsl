// The inertial rim has H=(ps^2+pb^2/b^2+pp^2/r^2)/2.
// Time momentum and pp are cyclic. Integrate (sigma,beta,ps,pb/h) in xi=lambda/h.
uniform int uCurveQuery;
vec3 pgStaticScale(vec3 q){float b=uParams.y-uParams.z*cos(q.x/uParams.z);return vec3(1.,b,uParams.x+b*cos(q.y));}
vec3 pgStaticUnitScale(vec3 q){float b=uParams.y/uParams.z-cos(q.x);return vec3(1.,b,uParams.x+uParams.z*b*cos(q.y));}
vec4 pgOffsetTrig(vec2 delta,vec4 base){
 vec2 x=delta,t=x*x,s,c;
 // Angle addition reuses each step's range reduction. The polynomial's
 // error on [-1,1] is below single-precision rounding; larger offsets
 // use the full elementary function without restricting the trajectory.
 if(max(abs(x.x),abs(x.y))<=1.){
  s=x*(1.+t*(-1./6.+t*(1./120.+t*(-1./5040.+t*(1./362880.-t/39916800.)))));
  c=1.+t*(-.5+t*(1./24.+t*(-1./720.+t*(1./40320.-t/3628800.))));
 }else{s=sin(x);c=cos(x);}
 return vec4(base.xz*c+base.yw*s,base.yw*c-base.xz*s).xzyw;
}
vec4 pgStaticFlow(vec2 delta,vec3 p,vec4 base,out float azimuth){
 vec4 tr=pgOffsetTrig(delta,base);float h=uParams.z,S=tr.x,b=uParams.y/h-tr.y,cb=tr.w,r=uParams.x+h*b*cb;
 float db=p.y/(b*b),df=p.z/(r*r);azimuth=h*df;
 return vec4(p.x,db,b*S*db*db+h*r*S*cb*df*df,-h*r*b*tr.z*df*df);
}
void pgStaticRK(vec3 q,vec3 p,float h,out vec3 Q,out vec3 P,out vec3 mean,out vec4 trig,out vec3 C,out vec2 Cp){
 trig=vec4(sin(q.x),cos(q.x),sin(q.y),cos(q.y));
 float f1,f2,f3,f4,f5,f6;
 vec4 k1=pgStaticFlow(vec2(0.),p,trig,f1),z=h*(1./5.*k1);
 vec4 k2=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f2);z=h*(3./40.*k1+9./40.*k2);
 vec4 k3=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f3);z=h*(44./45.*k1-56./15.*k2+32./9.*k3);
 vec4 k4=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f4);z=h*(19372./6561.*k1-25360./2187.*k2+64448./6561.*k3-212./729.*k4);
 vec4 k5=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f5);z=h*(9017./3168.*k1-355./33.*k2+46732./5247.*k3+49./176.*k4-5103./18656.*k5);
 vec4 k6=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f6),m=35./384.*k1+500./1113.*k3+125./192.*k4-2187./6784.*k5+11./84.*k6;
 mean=vec3(m.xy,35./384.*f1+500./1113.*f3+125./192.*f4-2187./6784.*f5+11./84.*f6);Q=q+h*mean;P=vec3(p.xy+h*m.zw,p.z);C=vec3(0.);Cp=vec2(0.);
 if(abs(Q.x)>HALFPI||abs(Q.y)>HALFPI){
  vec4 dense=-12715105075./11282082432.*k1+87487479700./32700410799.*k3-10690763975./1880347072.*k4+701980252875./199316789632.*k5-1453857185./822651844.*k6;
  float cf=-12715105075./11282082432.*f1+87487479700./32700410799.*f3-10690763975./1880347072.*f4+701980252875./199316789632.*f5-1453857185./822651844.*f6,f7;
  vec4 k7=pgStaticFlow(Q.xy-q.xy,P,trig,f7);dense+=69997945./29380423.*k7;
  C=vec3(dense.xy,cf+69997945./29380423.*f7);Cp=dense.zw;
 }
}
// Invert the endpoint-matching quadratic, then its quartic defect by one
// rational evaluation. Fixed work; no search, rejected step or RK replay.
// At an entering seam d=0 and v<0, select the second (returning) root.
float pgDenseEvent(float start,float v0,float A,float B,float C,float bound,float h){
 float orient=sign(bound),d=(bound-start)*orient/h,v=v0*orient,a=(A+B+C)*orient;
 float root=sqrt(v*v+4.*a*d),f=v<0.?(root-v)/(2.*a):2.*d/(root+v);
 float residual=f*f*((f-1.)*B+(f*f-1.)*C),derivative=v0+f*(2.*A+f*(3.*B+4.*f*C));
 return f-residual*derivative/(derivative*derivative-residual*(A+f*(3.*B+6.*f*C)));
}
// A step may leave a chart and return before its endpoint. Its quartic dense
// curve then has TWO crossings, although the endpoint is inside. Factor that
// polynomial analytically; reciprocal roots avoid dividing by a small quartic
// coefficient when the motion is almost quadratic. No boundary subdivision.
float pgDenseTurn(float q,float v,float A,float B,float C,float edge,float h){
 float d=(q-edge)/h,best=FAR;vec4 roots=vec4(FAR);bool reciprocal=abs(d)>abs(C);
 if(d==0.){
  if(v!=0.){float y=mouthCubicLargest(A/v,B/v,C/v);if(y>=1.)roots.x=1./y;}
  else if(A!=0.){vec2 y;if(mouthQuadratic(B/A,C/A,y)>0){float t=max(y.x,y.y);if(t>=1.)roots.x=1./t;}}
  reciprocal=false;
 }else if(reciprocal)roots=pmQuartic(v/d,A/d,B/d,C/d);
 else if(C!=0.)roots=pmQuartic(B/C,A/C,v/C,d/C);
 for(int i=0;i<4;i++){
  float f=roots[i];if(f>=FAR*.5)continue;if(reciprocal){if(f<1.)continue;f=1./f;}
  if(f>0.&&f<=1.&&(v+f*(2.*A+f*(3.*B+4.*f*C)))*edge>0.)best=min(best,f);
 }
 return best;
}
void pgStaticStep(vec3 q,vec3 p,inout float h,out vec3 Q,out vec3 P){
 vec3 mean,C;vec2 Cp;vec4 trig;pgStaticRK(q,p,h,Q,P,mean,trig,C,Cp);
 if(abs(Q.x)>HALFPI||abs(Q.y)>HALFPI){
  vec3 sc=pgStaticUnitScale(q),end=pgStaticUnitScale(Q),v0=p/(sc*sc),v1=P/(end*end);v0.z*=uParams.z;v1.z*=uParams.z;
  vec3 A=3.*mean-2.*v0-v1+C,B=v0+v1-2.*mean-2.*C;
  float event=2.;int axis=-1;float bound=0.;
  if(abs(Q.x)>HALFPI){bound=sign(Q.x)*HALFPI;event=pgDenseEvent(q.x,v0.x,A.x,B.x,C.x,bound,h);axis=0;}
  if(abs(Q.y)>HALFPI){float edge=sign(Q.y)*HALFPI,f=pgDenseEvent(q.y,v0.y,A.y,B.y,C.y,edge,h);if(f<event){event=f;bound=edge;axis=1;}}
  float unused;vec2 dp0=pgStaticFlow(vec2(0.),p,trig,unused).zw,dp1=pgStaticFlow(Q.xy-q.xy,P,trig,unused).zw,mp=(P.xy-p.xy)/h;
  vec2 Ap=3.*mp-2.*dp0-dp1+Cp,Bp=dp0+dp1-2.*mp-2.*Cp;
  Q=q+h*event*(v0+event*(A+event*(B+event*C)));Q[axis]=bound;
  P.xy=p.xy+h*event*(dp0+event*(Ap+event*(Bp+event*Cp)));h*=event;
 }
}
// A rim contains no ordinary surfaces. Carry canonical momenta continuously
// until the next chart event; the outer loop handles intersection/shading.
// A volumetric surface query consumes individual segments instead.
void pgStaticTransit(vec3 q,vec3 v,float temporal,int available,out vec3 Q,out vec3 V,out float distance,out int count){
 q.x/=uParams.z;vec3 P=v*pgStaticUnitScale(q);Q=q;distance=0.;count=0;
 float quality=pow(uStep/.1,.2),base=.28*quality/(uParams.z*sqrt(temporal*temporal+dot(v,v)));
 for(int j=0;j<available;j++){
  vec3 sc=pgStaticUnitScale(Q),k=P/(sc*sc);k.z*=uParams.z;float h=min(base,.35*quality/max(abs(k.x),1.e-7));
  h=min(h,.28*quality/max(max(abs(k.y),abs(k.z)),1.e-6));
  if(uCurveQuery!=0){float q=sqrt(uStep/.1);h=min(h,min(.055*q/(uParams.z*sqrt(temporal*temporal+dot(v,v))),.065*q/max(abs(k.x),1.e-7)));h=min(h,.06*q/max(max(abs(k.y),abs(k.z)),1.e-6));}
  vec3 next,momentum;pgStaticStep(Q,P,h,next,momentum);Q=next;P=momentum;distance+=h*uParams.z;count++;
  if(uCurveQuery!=0||abs(Q.x)>=HALFPI||abs(Q.y)>=HALFPI)break;
 }
 V=P/pgStaticUnitScale(Q);Q.x*=uParams.z;
}
