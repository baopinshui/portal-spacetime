// PROPER_CLOCK_UPGRADE
precision highp float;
precision highp int;
const float PI=3.141592653589793,TAU=6.283185307179586;
uniform vec3 uParams;
uniform vec2 uResolution;
uniform float uFov;
uniform vec4 uMotion; // omega, amplitude, frequency, acceleration-ramp turns
uniform int uRKStages; // fixed to 4 at runtime, preventing driver unrolling bloat
uniform ivec4 uCounts; // 8 vertices/mouths, 3 axes, 2 sides, 7 clock segments
float R(){return uParams.x;} float aa(){return uParams.y;} float hh(){return uParams.z;} float LL(){return PI*hh()*.5;}
float sm(float x){return x*x*x*(10.+x*(-15.+6.*x));}
float sm1(float x){return 30.*x*x*(1.-x)*(1.-x);}
float sm2(float x){return 60.*x*(1.-x)*(1.-2.*x);}
float si(float x){return x*x*x*x*(2.5+x*(-3.+x));}
vec3 movement(float t){float w=uMotion.x,D=8.*PI/w,z=mod(t+4.*PI/w,6.*D),phase=floor(z/D),x=clamp(z/D-phase,0.,1.),v0=0.,v1=0.,th=0.;int i=int(phase);if(i==0){v0=w;v1=w;th=-4.*PI;}else if(i==1){v0=w;th=4.*PI;}else if(i==2){v1=-w;th=8.*PI;}else if(i==3){v0=-w;v1=-w;th=4.*PI;}else if(i==4){v0=-w;th=-4.*PI;}else{v1=w;th=-8.*PI;}return vec3(th+D*(v0*x+(v1-v0)*si(x)),v0+(v1-v0)*sm(x),(v1-v0)*sm1(x)/D);}
vec3 blend(float s){float x=clamp((s+LL())/(2.*LL()),0.,1.);return vec3(sm(x),sm1(x)/(2.*LL()),sm2(x)/(4.*LL()*LL()));}
vec3 jj(vec3 x){return vec3(x.z,0.,-x.x);}
vec3 ry(vec3 x,float t){float c=cos(t),s=sin(t);return vec3(c*x.x+s*x.z,x.y,-s*x.x+c*x.z);}
vec3 qb(vec4 a,vec4 b,vec3 y){return (a.x*b.x-dot(a.yzw,b.yzw))*y+a.yzw*dot(b.yzw,y)+b.yzw*dot(a.yzw,y)+a.x*cross(b.yzw,y)+b.x*cross(a.yzw,y);}
struct Quat{vec4 q,t,s,tt,ts,ss;};
Quat quats(int kind,vec3 f,vec3 m){vec4 q,qf,qff,qt,qft,qtt;
 if(kind==1){float A=(1.-cos(PI*f.x))*.5,C=sin(PI*f.x)*.5,Af=PI*C,Aff=PI*PI*cos(PI*f.x)*.5,Cf=PI*cos(PI*f.x)*.5,Cff=-PI*PI*C,z=m.x*.5,co=cos(z),sn=sin(z),b=1.-co;
 q=vec4(1.-A*b,C*b,A*sn,C*sn);qf=vec4(-Af*b,Cf*b,Af*sn,Cf*sn);qff=vec4(-Aff*b,Cff*b,Aff*sn,Cff*sn);qt=vec4(-A*sn,C*sn,A*co,C*co)*.5;qtt=vec4(-A*co,C*co,-A*sn,-C*sn)*.25;qft=vec4(-Af*sn,Cf*sn,Af*co,Cf*co)*.5;
 }else{float z=f.x*m.x*.5,co=cos(z),sn=sin(z);vec4 d=vec4(-sn,0.,co,0.);q=vec4(co,0.,sn,0.);qf=d*m.x*.5;qff=-q*m.x*m.x*.25;qt=d*f.x*.5;qtt=-q*f.x*f.x*.25;qft=d*.5-q*f.x*m.x*.25;}
 return Quat(q,qt*m.y,qf*f.y,qtt*m.y*m.y+qt*m.z,qft*f.y*m.y,qff*f.y*f.y+qf*f.z);
}
struct Base{vec3 y,du,dv,ds,uu,uv,us,vv,vs,ss;float w,ws,wss;};
Base bas(vec4 z,int chart,bool extended){float u=z.y,v=z.z,s=z.w,b,S,C,w,ws,wss,bss;
 if(extended&&abs(s)>LL()){float k=sign(s);b=aa()+k*(s-k*LL());S=k;C=0.;w=k*hh();ws=0.;wss=0.;bss=0.;}
 else{C=cos(s/hh());S=sin(s/hh());b=aa()-hh()*C;w=hh()*S;ws=C;wss=-S/hh();bss=C/hh();}
 Base B;B.w=w;B.ws=ws;B.wss=wss;
 if(chart!=3){float sig=chart==2?-1.:1.;B.y=vec3(u,v,sig*b);B.du=vec3(1.,0.,0.);B.dv=vec3(0.,1.,0.);B.ds=vec3(0.,0.,sig*S);B.uu=vec3(0.);B.uv=vec3(0.);B.us=vec3(0.);B.vv=vec3(0.);B.vs=vec3(0.);B.ss=vec3(0.,0.,sig*bss);}
 else{float cb=cos(u),sb=sin(u),cp=cos(v),sp=sin(v),A=R()+b*cb;B.y=vec3(A*cp,A*sp,b*sb);B.du=vec3(-b*sb*cp,-b*sb*sp,b*cb);B.dv=vec3(-A*sp,A*cp,0.);B.ds=vec3(S*cb*cp,S*cb*sp,S*sb);B.uu=vec3(-b*cb*cp,-b*cb*sp,-b*sb);B.uv=vec3(b*sb*sp,-b*sb*cp,0.);B.us=vec3(-S*sb*cp,-S*sb*sp,S*cb);B.vv=vec3(-A*cp,-A*sp,0.);B.vs=vec3(-S*cb*sp,S*cb*cp,0.);B.ss=vec3(bss*cb*cp,bss*cb*sp,bss*sb);}
 return B;
}
float properClock(float T){float beta=uMotion.y*uMotion.z,b2=beta*beta;if(b2==0.)return T;float theta=uMotion.z*T,cycles=floor(theta/TAU),x=theta-cycles*TAU,s=sin(x),co=cos(x),I=x,mean=1.,total=x,rate=1.,power=co,coefficient=1.,bpower=1.;for(int n=1;n<=18;n++){float N=float(n);I=s*power/(2.*N)+(2.*N-1.)/(2.*N)*I;mean*=(2.*N-1.)/(2.*N);coefficient*=(N-1.5)/N;bpower*=b2;total+=coefficient*bpower*I;rate+=coefficient*bpower*mean;power*=co*co;}return (total+cycles*TAU*rate)/uMotion.z;}
// x=T, y=displacement, z=velocity, w=gamma.
vec4 harmonic(float T){float d=uMotion.y*sin(uMotion.z*T),v=uMotion.y*uMotion.z*cos(uMotion.z*T);return vec4(T,d,v,inversesqrt(1.-v*v));}
vec4 harmonicAtTau(float tau){if(uMotion.z==0.||uMotion.y==0.)return harmonic(tau);float T=tau/(properClock(TAU/uMotion.z)*uMotion.z/TAU);for(int j=0;j<5;j++){vec4 h=harmonic(T);float delta=(properClock(T)-tau)*h.w;T-=delta;if(abs(delta)<1.e-5)break;}return harmonic(T);}
vec2 properAcceleration(float tau){vec4 h=harmonicAtTau(tau);float ac=-uMotion.z*uMotion.z*h.y,j=-uMotion.z*uMotion.z*h.z;return vec2(h.w*h.w*h.w*ac,pow(h.w,4.)*j+3.*pow(h.w,6.)*h.z*ac*ac);}
vec4 properLocal(vec4 X){float t=X.x;for(int j=0;j<8;j++){vec4 h=harmonic(t);float dz=X.w+13.-h.y,res=t-X.x+h.z*dz,der=1.-h.z*h.z-uMotion.z*uMotion.z*h.y*dz,dt=res/max(der,.05);t-=clamp(dt,-10.,10.);if(abs(dt)<1.e-5)break;}vec4 h=harmonic(t);return vec4(properClock(t),X.y-12.,X.z,h.w*(X.w+13.-h.y-h.z*(X.x-t)));}
vec4 properWorld(vec4 X){vec4 h=harmonicAtTau(X.x);return vec4(h.x+h.w*h.z*X.w,12.+X.y,X.z,-13.+h.y+h.w*X.w);}
vec4 properLocalK(vec4 X,vec4 K){vec4 h=harmonicAtTau(X.x);float a=-pow(h.w,3.)*uMotion.z*uMotion.z*h.y;return vec4(h.w*(K.x-h.z*K.w)/(1.+a*X.w),K.y,K.z,h.w*(K.w-h.z*K.x));}
vec4 properWorldK(vec4 X,vec4 K){vec4 h=harmonicAtTau(X.x);float a=-pow(h.w,3.)*uMotion.z*uMotion.z*h.y,t=(1.+a*X.w)*K.x;return vec4(h.w*(t+h.z*K.w),K.y,K.z,h.w*(h.z*t+K.w));}

struct Geo{Base b;vec3 f,m,wt,ws,wtt,wts,wss;mat4 E;float L;};
float metricDot(Geo G,vec4 a,vec4 b){return dot(G.E*a,G.E*b)-G.L*G.L*a.x*b.x;}
vec3 bodyAngular(vec4 q,vec4 d){return 2.*(q.x*d.yzw-d.x*q.yzw-cross(q.yzw,d.yzw));}
// Orthogonal u/v tangents permit an exact 2x2 Schur solve. This avoids the
// cancellation of a generic 4x4 inverse when accumulated winding stretches s.
vec4 solveMetric(mat4 E,vec4 cov,float lapse){float lu=length(E[1].xyz),lv=length(E[2].xyz);vec3 U=E[1].xyz/lu,V=E[2].xyz/lv,N=cross(U,V);float tu=dot(E[0].xyz,U),tv=dot(E[0].xyz,V),tn=dot(E[0].xyz,N),su=dot(E[3].xyz,U),sv=dot(E[3].xyz,V),sn=dot(E[3].xyz,N),w=E[3].w,A=tn*tn-lapse*lapse,B=tn*sn,C=sn*sn+w*w,det=-(lapse*lapse*sn*sn+(lapse*lapse-tn*tn)*w*w),p=cov.x-cov.y*tu/lu-cov.z*tv/lv,q=cov.w-cov.y*su/lu-cov.z*sv/lv;float t=(C*p-B*q)/det,s=(A*q-B*p)/det;return vec4(t,cov.y/(lu*lu)-(tu*t+su*s)/lu,cov.z/(lv*lv)-(tv*t+sv*s)/lv,s);}
// Constraint stabilization: retain all three canonical spatial momenta and
// solve H=0 for p_t on the past-directed branch. Frequency is never reset.
vec4 nullProject(Geo G,vec4 k){mat4 E=G.E;float lu=length(E[1].xyz),lv=length(E[2].xyz);vec3 U=E[1].xyz/lu,V=E[2].xyz/lv,N=cross(U,V);vec4 ambient=E*k;float au=dot(ambient.xyz,U),av=dot(ambient.xyz,V),an=dot(ambient.xyz,N),tu=dot(E[0].xyz,U),tv=dot(E[0].xyz,V),tn=dot(E[0].xyz,N),su=dot(E[3].xyz,U),sv=dot(E[3].xyz,V),sn=dot(E[3].xyz,N),w=E[3].w,C=sn*sn+w*w,P=sn*an+w*ambient.w,kt=-sqrt(max((P*P+C*(au*au+av*av))/(G.L*G.L*sn*sn+(G.L*G.L-tn*tn)*w*w),0.)),ks=(P-sn*tn*kt)/C;return vec4(kt,(au-tu*kt-su*ks)/lu,(av-tv*kt-sv*ks)/lv,ks);}
Geo geo(int kind,vec4 z,int chart,bool extended){Geo G;G.L=1.;G.b=bas(z,chart,extended);G.f=blend(z.w);G.m=movement(z.x);Base B=G.b;vec3 f=G.f;G.wt=vec3(0.);G.ws=vec3(0.);G.wtt=vec3(0.);G.wts=vec3(0.);G.wss=vec3(0.);
 if(kind==0){G.wt=vec3(0.,f.x*G.m.y,0.);G.ws=vec3(0.,f.y*G.m.x,0.);G.wtt=vec3(0.,f.x*G.m.z,0.);G.wts=vec3(0.,f.y*G.m.y,0.);G.wss=vec3(0.,f.z*G.m.x,0.);}
 if(kind==1){Quat Q=quats(kind,f,G.m);G.wt=bodyAngular(Q.q,Q.t);G.ws=bodyAngular(Q.q,Q.s);G.wtt=bodyAngular(Q.q,Q.tt);G.wts=bodyAngular(Q.q,Q.ts);G.wss=bodyAngular(Q.q,Q.ss);}
 // A common orthogonal ambient rotation cancels from all metric contractions.
 if(kind<2)G.E=mat4(vec4(cross(G.wt,B.y),0.),vec4(B.du,0.),vec4(B.dv,0.),vec4(B.ds+cross(G.ws,B.y),B.ws));
 else if(kind==2)G.E=mat4(vec4(f.x*G.m.y*jj(B.y),0.),vec4(B.du,0.),vec4(B.dv,0.),vec4(B.ds,B.ws));
 else{G.L=1.+f.x*properAcceleration(z.x).x*B.y.z;G.E=mat4(vec4(0.),vec4(B.du,0.),vec4(B.dv,0.),vec4(B.ds,B.ws));}
 return G;
}
vec4 connection(int kind,vec4 z,vec4 k,Geo G){Base B=G.b;vec3 yd=B.du*k.y+B.dv*k.z+B.ds*k.w,ydd=B.uu*k.y*k.y+B.vv*k.z*k.z+B.ss*k.w*k.w+2.*(B.uv*k.y*k.z+B.us*k.y*k.w+B.vs*k.z*k.w);vec4 acc,lo;
 if(kind<2){vec3 w=G.wt*k.x+G.ws*k.w,wd=G.wtt*k.x*k.x+2.*G.wts*k.x*k.w+G.wss*k.w*k.w;acc=vec4(ydd+2.*cross(w,yd)+cross(wd,B.y)+cross(w,cross(w,B.y)),B.wss*k.w*k.w);lo=transpose(G.E)*acc;}
 else if(kind==3){vec2 a=properAcceleration(z.x);vec3 Li=G.f.x*a.x*vec3(B.du.z,B.dv.z,B.ds.z)+vec3(0.,0.,G.f.y*a.x*B.y.z);float Lt=G.f.x*a.y*B.y.z;acc=vec4(ydd,B.wss*k.w*k.w);lo=transpose(G.E)*acc;lo.x-=G.L*(Lt*k.x*k.x+2.*dot(Li,k.yzw)*k.x);lo.yzw+=G.L*Li*k.x*k.x;}
 else{vec3 Wd=G.f.x*G.m.y*jj(yd)+G.f.y*G.m.y*k.w*jj(B.y),Wt=G.f.x*G.m.z*jj(B.y);acc=vec4(ydd+k.x*(Wt*k.x+Wd),B.wss*k.w*k.w);vec4 K=G.E*k;lo=transpose(G.E)*acc;lo.x+=dot(vec4(Wd,0.),K);lo.y-=k.x*dot(vec4(G.f.x*G.m.y*jj(B.du),0.),K);lo.z-=k.x*dot(vec4(G.f.x*G.m.y*jj(B.dv),0.),K);lo.w-=k.x*dot(vec4(G.f.x*G.m.y*jj(B.ds)+G.f.y*G.m.y*jj(B.y),0.),K);}
 return solveMetric(G.E,lo,G.L);
}
vec4 accel(int kind,vec4 z,vec4 k,int chart){return -connection(kind,z,k,geo(kind,z,chart,false));}
void rk4(int kind,vec4 z,vec4 k,int chart,float dl,out vec4 Z,out vec4 K){vec4 sumZ=vec4(0.),sumK=vec4(0.),previousK=k,previousA=vec4(0.);for(int stage=0;stage<uRKStages;stage++){float offset=stage==0?0.:stage==3?1.:.5,weight=stage==0||stage==3?1.:2.;vec4 zk=z+dl*offset*previousK,kk=k+dl*offset*previousA,a=accel(kind,zk,kk,chart);sumZ+=weight*kk;sumK+=weight*a;previousK=kk;previousA=a;}Z=z+dl*sumZ/6.;K=k+dl*sumK/6.;}
vec3 center(int i,float t){vec3 c;
 if(i==0)c=vec3(-12,0,0);else if(i==1)c=vec3(-5,0,0);else if(i==2)c=vec3(5,0,0);else if(i==3)c=vec3(12,0,0);else if(i==4)c=vec3(-12,0,-13);else if(i==5)c=vec3(-5,0,-13);else if(i==6)c=vec3(5,0,-13);else c=vec3(12,0,-13.+uMotion.y*sin(uMotion.z*t));return c;
}
vec3 mouthVel(int i,float t){return i==7?vec3(0.,0.,uMotion.y*uMotion.z*cos(uMotion.z*t)):vec3(0.);}
float angle(int i,float t){return i%2==1&&i<6?movement(t).x:0.;}
float rate(int i,float t){return i%2==1&&i<6?movement(t).y:0.;}
vec3 localPoint(int i,vec3 p,float t){return i==7?properLocal(vec4(t,p)).yzw:ry(p-center(i,t),-angle(i,t));}
vec3 tint(int pair){if(pair==0)return vec3(.18,.82,.96);if(pair==1)return vec3(.83,.42,.98);if(pair==2)return vec3(1.,.65,.24);return vec3(.31,.93,.65);}
