
// In the common chart the Weyl connection is LC(g0). X=(ct,x,y,z).
// F: big -> small. Transport of wave covectors uses the reciprocal dilation.
vec4 zBoost(vec4 x,float b){
 return vec4(uGamma*(x.x+b*x.w),x.yz,uGamma*(x.w+b*x.x));
}
vec4 localX(vec4 X,int m){return m==0?X:2.*zBoost(X,-uBeta);}
vec4 worldX(vec4 X,int m){return m==0?X:.5*zBoost(X,uBeta);}

// A cylindrical cut is a re-cut of the flat part only. The top z²-T²=R²
// is preserved by a boost. The two walls of the cut do not intersect.
// kind 1: wall, 2: cap, 3: inner rim, 4: outer rim.
// Match the next bank by identity, never by an arbitrary forward offset.
void portalEvent(vec4 X,vec4 K,int m,int last,int bank,inout float best,inout int kind,inout int mouth){
 vec4 P=localX(X,m),D=localX(K,m);
 float R=uParams.x,a=uParams.y;
 bool here=bank==m;
 float A=dot(D.yz,D.yz),B=dot(P.yz,D.yz);
 if(A>0.){
  vec2 roots=vec2(FAR);
  if(here&&(last==1||last==3))roots.x=-2.*B/A;
  else{
   float c=P.y*D.z-P.z*D.y,det=R*R*A-c*c;
   if(det>0.){
    float h=-B-(B>=0.?1.:-1.)*sqrt(det);
    roots=vec2(h/A,(dot(P.yz,P.yz)-R*R)/h);
   }
  }
  for(int i=0;i<2;i++){
   float s=roots[i];if(s<=0.||s>=best)continue;
   float z=P.w+s*D.w,t=P.x+s*D.x;
   if(abs(z)<=a){
    if(B+s*A>0.){best=s;kind=3;mouth=m;}
   }else if(z>a && (z-abs(t))*(z+abs(t))<=R*R){best=s;kind=1;mouth=m;}
  }
 }
 // Intersect z>0 hyperboloid in factored null coordinates; allow either root.
 float ca=(D.w-D.x)*(D.w+D.x),cb=P.w*D.w-P.x*D.x;
 vec2 cap=vec2(FAR);
 if(here&&last==2){if(ca!=0.)cap.x=-2.*cb/ca;}
 else{
  float wedge=P.x*D.w-P.w*D.x,disc=wedge*wedge+ca*R*R;
  if(disc>0.){
   float h=-cb-(cb>=0.?1.:-1.)*sqrt(disc);
   if(ca!=0.)cap.x=h/ca;
   cap.y=((P.w-P.x)*(P.w+P.x)-R*R)/h;
  }
 }
 for(int i=0;i<2;i++){
  float s=cap[i];if(s<=0.||s>=best)continue;
  vec3 p=P.yzw+s*D.yzw;
  if(p.z>0.&&dot(p.xy,p.xy)<R*R){best=s;kind=2;mouth=m;}
 }
 // An outgoing ray cannot enter the same convex body again on this segment.
 if(!(here&&(last==3||last==4))){
  float s=mouthHitLocal(P.yzw,D.yzw,best);
  if(s<best){best=s;kind=4;mouth=m;}
 }
}
void rimEntry(vec4 X,vec4 K,int m,int kind,out vec3 q,out vec3 v,out float t,out float dT,out float gain){
 vec4 P=localX(X,m),D=m==0?K:zBoost(K,-uBeta);
 float k=m==0?-1.:1.,r=length(P.yz);
 vec2 er=P.yz/r;float vr=dot(D.yz,er),vp=dot(D.yz,vec2(-er.y,er.x));
 if(kind==4){
  vec2 sc=normalize(vec2(max(r-uParams.x,0.),k*P.w));
  q=vec3(k*uParams.y,atan(sc.y,sc.x),atan(er.y,er.x));
  v=vec3(k*sc.x*vr+sc.y*D.w,-sc.y*vr+k*sc.x*D.w,vp);
 }else{
  q=vec3(-k*P.w,-k*HALFPI,atan(er.y,er.x));
  v=vec3(-k*D.w,k*vr,vp);
 }
 t=P.x;gain=length(v);v/=gain;dT=D.x/gain;
}
void rimExit(vec3 q,vec3 v,float t,float dT,out vec4 X,out vec4 K,out int m,out int last){
 vec2 er=vec2(cos(q.z),sin(q.z));float vr,z,dz,r;float k;
 if(abs(q.x)>=uParams.y && q.x*v.x>=0.){
  last=4;k=sign(q.x);float cb=cos(q.y),sb=sin(q.y);
  r=uParams.x+uParams.y*cb;z=k*uParams.y*sb;
  vr=k*cb*v.x-sb*v.y;dz=sb*v.x+k*cb*v.y;
 }else{
  last=3;k=-sign(q.y);r=uParams.x;z=-k*q.x;vr=k*v.y;dz=-k*v.x;
 }
 m=k>0.?1:0;X=worldX(vec4(t,r*er,z),m);
 K=vec4(dT,vr*er+v.z*vec2(-er.y,er.x),dz);
 if(m==1)K=zBoost(K,uBeta);
}

// The v3.3 worldtube table is constant. Only the small frame and its
// attached markers move. No surface or texture is placed on a cut.
float weylScene(vec4 X,vec4 K,float limit){
 float best=limit;nearestRow=-1;
 for(int row=0;row<uObjectCount;row++){
  vec4 O=obj(row,0),info=obj(row,6),sz=obj(row,5),meta=obj(row,7);
  int shape=int(info.w+.5);
  if(!uMarkers&&(shape==5||meta.y>=2.))continue;
  vec4 U=obj(row,1);
  vec4 xp=X-O;
  vec4 P=U.w==0.?xp:zBoost(xp,-uBeta),D=U.w==0.?K:zBoost(K,-uBeta);
  vec3 p=P.yzw,d=D.yzw;
  if(shape==4){
   if(d.y!=0.)acceptObjectHit(row,-p.y/d.y,vec3(0.,-sign(d.y),0.),p,d,X,K,P.x,D.x,best);
   continue;
  }
  float a=dot(d,d),b=dot(p,d);
  vec3 miss=p+clamp(-b/a,0.,best)*d;if(dot(miss,miss)>dot(sz.xyz,sz.xyz))continue;
  if(shape==1){
   vec2 roots=quadraticRoots(a,b,dot(p,p)-sz.x*sz.x);
   for(int j=0;j<2;j++){float s=roots[j];if(s<best)acceptObjectHit(row,s,unit(p+s*d),p,d,X,K,P.x,D.x,best);}
  }else if(shape==5){
   portalLabelHit(row,p,d,sz.xyz,meta.y>.5,X,K,P.x,D.x,best);
  }else{
   vec2 s;vec3 n,f;
   if(bodySlab(p,d,sz.xyz,s,n,f)){
    acceptObjectHit(row,s.x,n,p,d,X,K,P.x,D.x,best);
    acceptObjectHit(row,s.y,f,p,d,X,K,P.x,D.x,best);
   }
  }
 }
 return best;
}

// Track Lz across each dilation, including after a curved transit.
// Without this constant, roundoff in an unfolded image grows by 2 per lap.
float crossZ(vec2 p,vec2 v){return p.x*v.y-p.y*v.x;}
void orientWall(vec4 X,inout vec4 K,float L){
 vec2 er=normalize(X.yz);float vt=L/length(X.yz);
 vec2 mer=vec2(dot(er,K.yz),K.w);
 float m=length(mer);if(m==0.||abs(vt)>=1.)return;
 mer*=sqrt((1.-vt)*(1.+vt))/m;
 K.yz=mer.x*er+vt*vec2(-er.y,er.x);K.w=mer.y;
}
// All background solids are outside rho=R+a. The moving markers and
// their rim are confined to |z_local| <= .061 R. Use strict inequalities.
// Status 1 proves no future source. 2 proves only no hit WITHIN budget.
int emptyTail(vec4 X,vec4 K,int m,int kind,int left,float L){
 float R=uParams.x,B=uMarkers?.062*R:uParams.y,h=length(K.yz);
 if(m==0){
  // In the right wedge, chi=sqrt(z²-T²) is superadditive. Each lap
  // starts at chi >= B/2 and gains >= B/2 on its way to the outer wall,
  // or reaches the large cap first. In the small frame chi starts at >= B.
  float chi=(X.w-X.x)*(X.w+X.x);
  if((kind==2||dot(X.yz,K.yz)>0.)&&X.w>0.&&X.w>abs(X.x)&&chi>.25*B*B&&K.w>abs(K.x)
    && (K.w-K.x)*(K.w+K.x)*R*R>B*B*h*h)return 1;
  if(kind!=1||dot(X.yz,K.yz)<=0.||X.x+X.w>=0.||K.x+K.w>0.)return 0;
  // Long almost-static null sequences: certify all remaining hits on
  // outward cylinders directly, independent of numerical range of 2^N.
  // Along the j-th developed segment, z_j=2^-j (Lambda^j X).z
  // + d_j (Lambda^j K).z/h, d_j>=R/2 and j/2^j<=1/2 for j>=1.
  float a=uBeta/(1.-uBeta),x=float(left)*a;
  if(x<.1&&X.w>0.&&localX(X,1).w>B&&K.w>0.&&
      .5*R*(K.w+1.01*x*K.x)>h*(B+.51*a*abs(X.x)))return 2;
 }else if(kind==1&&dot(X.yz,K.yz)<0.&&X.x < -abs(X.w)&&K.x<=-abs(K.w)){
  // Reverse laps double the transverse impact parameter. For a ray
  // staying inward the displacement to the small cut is < R, and its
  // negative axial slope can only decrease in magnitude with each boost.
  if((X.w-B)*h>2.*R*max(0.,-K.w)){
   // The same bound certifies all remaining laps if the developed
   // impact never reaches the small cylinder. A central observer gives
   // an entire aperture of exactly radial rays.
   if(L==0.)return 1;
   if(log2(abs(L)/(R*h)) < -float(left)-.001)return 2;
  }
 }
 return 0;
}
