// Continuous canonical transport between chart/surface events. Keep the
// momentum, metric and endpoint tangent alive across ordinary RK steps.
// A queried surface consumes one segment; an empty chart consumes the run.
// Dormand-Prince fifth-order propagation and Shampine quartic dense output.
// Only the fifth-order formula is evaluated: no embedded error, retry or
// rejection loop. The endpoint derivative becomes the next first stage.
// Coefficient reference: scipy/integrate/_ivp/rk.py, RK45 A/B/P tables.
void pgMotionRK(int pair,int chart,vec4 z,vec4 p,float h,vec4 k1,vec4 d1,out vec4 Z,out vec4 P,out vec4 meanK,out vec4 k7,out vec4 d7,out vec4 C,out vec4 Cp){
 vec4 k2=vec4(0.),d2=k2,k3=k2,d3=k2,k4=k2,d4=k2,k5=k2,d5=k2,k6=k2,d6=k2;
 // One flow call site. The stage count is a uniform (four + one), so every
 // active lane executes the same fixed six-stage formula while the native
 // compiler shares the large Hamiltonian body across stages.
 for(int stage=0;stage<uProperStages+1;stage++){
  vec4 dx,dp;
  if(stage==0){dx=1./5.*k1;dp=1./5.*d1;}
  else if(stage==1){dx=3./40.*k1+9./40.*k2;dp=3./40.*d1+9./40.*d2;}
  else if(stage==2){dx=44./45.*k1-56./15.*k2+32./9.*k3;dp=44./45.*d1-56./15.*d2+32./9.*d3;}
  else if(stage==3){dx=19372./6561.*k1-25360./2187.*k2+64448./6561.*k3-212./729.*k4;dp=19372./6561.*d1-25360./2187.*d2+64448./6561.*d3-212./729.*d4;}
  else{dx=9017./3168.*k1-355./33.*k2+46732./5247.*k3+49./176.*k4-5103./18656.*k5;dp=9017./3168.*d1-355./33.*d2+46732./5247.*d3+49./176.*d4-5103./18656.*d5;}
  pgUnitFlow(pair,chart,z+h*dx,p+h*dp,k6,d6);
  if(stage==0){k2=k6;d2=d6;}else if(stage==1){k3=k6;d3=d6;}else if(stage==2){k4=k6;d4=d6;}else if(stage==3){k5=k6;d5=d6;}
 }
 meanK=35./384.*k1+500./1113.*k3+125./192.*k4-2187./6784.*k5+11./84.*k6;
 Z=z+h*meanK;P=p+h*(35./384.*d1+500./1113.*d3+125./192.*d4-2187./6784.*d5+11./84.*d6);
 C=Cp=vec4(0.);
 // Finish all uses of stages 1..6 before evaluating the endpoint. Keeping
 // those 48 scalar derivatives live across another flow raises register use.
 {
  C=-12715105075./11282082432.*k1+87487479700./32700410799.*k3-10690763975./1880347072.*k4+701980252875./199316789632.*k5-1453857185./822651844.*k6;
  Cp=-12715105075./11282082432.*d1+87487479700./32700410799.*d3-10690763975./1880347072.*d4+701980252875./199316789632.*d5-1453857185./822651844.*d6;
 }
 pgUnitFlow(pair,chart,Z,P,k7,d7);
 C+=69997945./29380423.*k7;Cp+=69997945./29380423.*d7;
}
float pgMotionPlane(float q,float v,float A,float B,float C,float edge,float h){
 float orient=sign(edge),d=(edge-q)*orient/h,w=v*orient,a=(A+B+C)*orient,root=sqrt(w*w+4.*a*d);
 float f=w<0.?(root-w)/(2.*a):2.*d/(root+w);
 float F=f*f*((f-1.)*B+(f*f-1.)*C),D=v+f*(2.*A+f*(3.*B+4.*f*C));
 return f-F*D/(D*D-F*(A+f*(3.*B+6.*f*C)));
}
float pgCircleEvent(vec2 q,vec2 v,vec2 mean,vec2 A,vec2 B,vec2 C,float h){
 // Match the initial radial derivative as well as the endpoint. A step
 // starting on the circle may first enter the disk and then leave it.
 float r=length(q),gap=(uParams.x-r)*(uParams.x+r)/(2.*h),b=dot(q,v);
 float a=dot(q,mean-v)+.5*h*dot(mean,mean),root=sqrt(b*b+4.*a*gap);
 float f=b<0.?(root-b)/(2.*a):2.*gap/(root+b);
 vec2 chord=v+f*(A+f*(B+f*C)),x=q+h*f*chord,dx=v+f*(2.*A+f*(3.*B+4.*f*C));
 float F=f*(dot(q,chord)+.5*h*f*dot(chord,chord))-gap,D=dot(x,dx);
 float halfDD=.5*h*dot(dx,dx)+dot(x,A+f*(3.*B+6.*f*C));
 return f-F*D/(D*D-F*halfDD);
}
void pgMotionTransit(int pair,int chart,vec4 z,vec4 frame,PG G,vec4 k,float rayScale,int available,bool segmentOnly,out vec4 Z,out vec4 F,out vec4 K,out float distance,out int count){
 int si=chart==3?1:3;float thickness=uParams.z;
 vec3 spatialP=G.sc*frame.yzw;
 vec4 p=vec4(dot(G.beta,spatialP)-G.N*frame.x,spatialP);if(chart==3)p.z/=thickness;
 Z=z;Z[si]/=thickness;F=frame;K=k;distance=0.;count=0;
 bool steadyControls=uProperConstant[2*pair]!=0&&uProperConstant[2*pair+1]!=0;
 float angularRate=max(uProperControlBounds[2*pair].y,uProperControlBounds[2*pair+1].y);
 float quality=pow(uStep/.1,.2);vec4 v0,d0;pgUnitFlow(pair,chart,Z,p,v0,d0);
 for(int j=0;j<available;j++){
  float h=min(.4*quality/(thickness*length(F)),(chart==3?.5:.9)*quality/max(abs(v0[si]),1.e-7));
  // Normal momentum can turn while sigma' is zero. Bound the dimensionless
  // phase-space advance, not distance to a seam; no retry or rejected step.
  h=min(h,.65*quality/max(abs(v0[si])+sqrt(abs(d0[si])),1.e-7));
  if(chart==3)h=min(h,.4*quality/max(max(abs(v0.z),abs(v0.w)),1.e-6));
  // Surface queries retain their original chord resolution. Empty charts
  // use the higher-order transport step independently of material sampling.
  if(segmentOnly){float q=sqrt(uStep/.1);h=min(h,min(.055*q/(thickness*length(F)),.065*q/max(abs(v0[si]),1.e-7)));if(chart==3)h=min(h,.06*q/max(max(abs(v0.z),abs(v0.w)),1.e-6));}
  // Bound the relative change of spatial momentum in the orthonormal frame.
  // A trapped ray can change frequency quickly even at fixed coordinates.
  if(uRayMix==0.){
   float rate=length(d0.yzw/pgUnitGeometry.yzw);
   if(rate>0.)h=min(h,.35*quality*length(F.yzw)/rate);
  }
  // Constant body-frame controls give a stationary throat. In that case
  // resolve the angular phase, independently of the exterior pose table.
  if(!steadyControls)h=min(h,pmTimeStep(pair,Z.x,v0.x));
  else if(angularRate*abs(v0.x)*h>.2*quality)h=.2*quality/(angularRate*abs(v0.x));
  vec4 next,momentum,mean,v1,d1,C,Cp;pgMotionRK(pair,chart,Z,p,h,v0,d0,next,momentum,mean,v1,d1,C,Cp);
  bool turning=v0[si]*v1[si]<0.||(chart==3&&v0.z*v1.z<0.);
  bool boundary=!pgUnitInside(chart,next);
  if(boundary||turning){
   vec4 A=3.*mean-2.*v0-v1+C,B=v0+v1-2.*mean-2.*C;
   float event=2.,bound=0.;int axis=-1;
   if(abs(next[si])>HALFPI){bound=sign(next[si])*HALFPI;event=pgMotionPlane(Z[si],v0[si],A[si],B[si],C[si],bound,h);axis=si;}
   if(v0[si]*v1[si]<0.)for(int side=0;side<2;side++){float edge=side==0?-HALFPI:HALFPI,f=pgDenseTurn(Z[si],v0[si],A[si],B[si],C[si],edge,h);if(f<event){event=f;bound=edge;axis=si;}}
   if(chart==3){
    if(abs(next.z)>HALFPI){float edge=sign(next.z)*HALFPI,f=pgMotionPlane(Z.z,v0.z,A.z,B.z,C.z,edge,h);if(f<event){event=f;bound=edge;axis=2;}}
    if(v0.z*v1.z<0.)for(int side=0;side<2;side++){float edge=side==0?-HALFPI:HALFPI,f=pgDenseTurn(Z.z,v0.z,A.z,B.z,C.z,edge,h);if(f<event){event=f;bound=edge;axis=2;}}
   }else if(dot(next.yz,next.yz)>uParams.x*uParams.x){
    float f=pgCircleEvent(Z.yz,v0.yz,mean.yz,A.yz,B.yz,C.yz,h);if(f<event){event=f;axis=0;}
   }
   boundary=event<=1.;
   if(boundary){
   vec4 mp=(momentum-p)/h,Ap=3.*mp-2.*d0-d1+Cp,Bp=d0+d1-2.*mp-2.*Cp;
   next=Z+h*event*(v0+event*(A+event*(B+event*C)));
   if(axis==0)next.yz*=uParams.x/length(next.yz);else next[axis]=bound;
   momentum=p+h*event*(d0+event*(Ap+event*(Bp+event*Cp)));h*=event;
   }
  }
  Z=next;p=momentum;distance+=h*thickness;count++;
  if(boundary){G=pgMetric(pair,chart,pgUnitDecode(chart,Z));vec4 physical=p;if(chart==3)physical.z*=thickness;if(uRayMix==0.){vec3 local=physical.yzw/G.sc;F=vec4(-length(local),local);K=pgCoord(G,F);}else{K=pgRaise(G,physical);F=pgFrame(G,K);}}
  else{K=v1/thickness;K[si]=v1[si];F=vec4(pgUnitGeometry.x*K.x,p.yzw/pgUnitGeometry.yzw);}
  v0=v1;d0=d1;
  if(boundary||segmentOnly||frequencyLimitColor(-F.x*rayScale)>=0.)break;
 }
 Z=pgUnitDecode(chart,Z);
}
