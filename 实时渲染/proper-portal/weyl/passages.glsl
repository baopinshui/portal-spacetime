// A cut is one bank of the cylinder and its cap, expressed in the
// inertial development of each mouth. w=sign*z. H=max(h,T+b).
uniform vec4 uCut[16];  // sign, h, (b+epoch), low
uniform vec4 uCutTilt[16]; // transverse displacement per unit w, start w, rim bound
uniform float uWindow[16]; // inner radius for a moving outer annulus
uniform float uCutClock[16]; // epoch * (paired dilation - 1)
uniform vec3 uEmptyCone;
uniform ivec2 uCutContact;
int lastBank=-1,lastPiece=0;
// In big-mouth coordinates F sends T+w to d + k exp(eta) (T+w).
// On the invariant half-line T+w>lower, each lap starts with w>=wMin.
// A positive axial boost increases dw/|dx_perp| when dw>dT>=0.
// Thus the ray clears the small markers and reaches the big cap or its
// outward wall at w>a. The same inequalities hold for every later lap.
bool emptyLaps(int m,int part,vec4 X,vec4 K){
 if(float(m+1)!=uEmptyCone.x)return false;
 vec4 P=mouthLocalEvent(m,X),D=mouthLocalFour(m,K);float signZ=uCut[m].x;
 float w=signZ*D.w;
 return (part!=1||dot(P.yz,D.yz)>0.)&&P.x+signZ*P.w>uEmptyCone.y
  &&D.x>=0.&&w>D.x&&w>length(D.yz)*uEmptyCone.z;
}
float cutHit(int m,vec4 X,vec4 K,float limit,out int piece,out vec2 gap){
 vec4 C=uCut[m];piece=0;
 gap=vec2(FAR);
 if(C.x==0.)return FAR;
 vec4 P=mouthLocalEvent(m,X),D=mouthLocalFour(m,K);vec3 H=uCutTilt[m].xyz;
 float R=uWindow[m]>0.?uWindow[m]:uParams.x*uScaleMap[m].x;
 int last=lastBank==m?lastPiece:0;
 // A rim exit has rho>=R exactly. When its radial derivative is
 // nonnegative the complete outgoing chord misses the cut cylinder.
 // Re-solving the zero-distance root can create a spurious inverse lap.
 if(last==4&&H.z==0.&&uProperRanges[m].y<2.&&uWindow[m]==0.&&dot(P.yz,D.yz)>=0.){
  gap=vec2(0.);return FAR;
 }
 // The starting point is exactly on H(T). Moving faster than both
 // branches puts the whole half-ray above the slab, including at its rim.
 if((last==2||last==5)&&C.x*D.w>max(0.,D.x)){gap=vec2(0.,FAR);return FAR;}
 float best=FAR;
 float A=dot(D.yz,D.yz),b=dot(P.yz,D.yz);
 if(A>0.){
  vec2 roots=vec2(FAR);
  if((last==1&&H.z==0.)||last==3)roots=vec2(-2.*b/A,0.);
  else{
   float f=P.y*D.z-P.z*D.y,d=R*R*A-f*f;
   if(d>0.){
    float q=-b-(b>=0.?1.:-1.)*sqrt(d);
    roots=vec2(q/A,(dot(P.yz,P.yz)-R*R)/q);
   }
  }
  gap=max(vec2(0.),vec2(min(roots.x,roots.y),max(roots.x,roots.y)));
  for(int n=0;n<2;n++){
   float s=roots[n];if(s<=0.||s>=limit)continue;
   float z=C.x*(P.w+s*D.w);
   if(z<C.w||z>max(C.y,C.z+P.x+s*D.x)||(H.z>0.&&z>H.z))continue;
   float tau=P.x+s*D.x;
   if(uProperRanges[m].y>=2.&&(uProperMeta[m].y<.5||uWindow[m]>0.)){
    PM F;vec4 point=pmLocate(m,X+s*K,F);z=C.x*point.w;tau=point.x;
   }
   float B=uParams.y*(uPulse[m].x>0.?atLocal(m,tau).x:uScaleMap[m].x);
   if(z>B){best=limit=s;piece=1;}
   else if(z>=-B&&b+s*A>0.){best=limit=s;piece=3;}
  }
 }else if(dot(P.yz,P.yz)<R*R)gap.x=0.;
 if(H.z>0.){
  vec2 r=P.yz-H.xy*(C.x*P.w-H.z),v=D.yz-H.xy*(C.x*D.w);
  float a=dot(v,v),b=dot(v,r),f=r.x*v.y-r.y*v.x,d=a*R*R-f*f;
  if(a>0.&&d>0.){
   float q=-b-(b>=0.?1.:-1.)*sqrt(d);
   vec2 roots=last==1?vec2(-2.*b/a,0.):vec2(q/a,(dot(r,r)-R*R)/q);
   for(int n=0;n<2;n++){
    float s=roots[n],z=C.x*(P.w+s*D.w);
    if(s>0.&&s<limit&&z>H.z&&z<=max(C.y,P.x+s*D.x+C.z)){best=limit=s;piece=1;}
   }
  }
 }
 for(int n=0;n<2;n++){
  if(last==2+3*n||(n==1&&C.z< -1.e28))continue;
  float slope=n==0?C.x*D.w:C.x*D.w-D.x;
  if(slope==0.)continue;
  float s=((n==0?C.y:P.x+C.z)-C.x*P.w)/slope;
  if(s<=0.||s>=limit)continue;
  if((P.x+D.x*s+C.z>C.y)!=(n==1))continue;
  vec2 r=P.yz+s*D.yz-H.xy*(C.x*(P.w+s*D.w)-H.z);
  if(dot(r,r)<R*R){best=limit=s;piece=2+3*n;}
 }
 return best;
}
// The old disk solver now visits only the exterior radial intervals. The
// central interval is empty in this development, even for an accelerating
// aperture. Both endpoints of the interval are exact cylinder roots.
float atlasHit(int m,vec4 X,vec4 K,float limit,out int piece){
 vec2 gap;float best=cutHit(m,X,K,limit,piece,gap);
 bool host=uCut[m].x!=0.;
 if(host&&lastBank==m&&(lastPiece==3||lastPiece==4)&&uProperRanges[m].y<2.&&uWindow[m]==0.)return best;
 limit=min(limit,best);
 vec2 bounds=vec2(0.,limit);
 if(host){
  vec4 P=mouthLocalEvent(m,X),D=mouthLocalFour(m,K);
  float dir=uCut[m].x,w=dir*P.w,v=dir*D.w;
  float pad=2.e-5*uParams.x*uScaleMap[m].x;
  vec2 slab=vec2(uCut[m].w-pad,uCutTilt[m].w+pad)-w;
  if(v==0.){if(slab.x>0.||slab.y<0.)return best;}
  else{
   slab/=v;
   bounds=vec2(max(0.,min(slab.x,slab.y)),min(limit,max(slab.x,slab.y)));
   if(bounds.y<=bounds.x)return best;
  }
  // An axially moving rim still lies in a fixed radial annulus. Only
  // retain the parts of the axial slab that can reach the outer radius.
  if(uWindow[m]==0.&&uProperRanges[m].y>=2.){
   float a=dot(D.yz,D.yz),r=(uParams.x+uParams.y)*uScaleMap[m].x+pad;
   float wedge=P.y*D.z-P.z*D.y,disc=a*r*r-wedge*wedge;
   if(a>0.){
    if(disc<0.)return best;
    float b=-dot(P.yz,D.yz),root=sqrt(disc);
    bounds.x=max(bounds.x,(b-root)/a);bounds.y=min(bounds.y,(b+root)/a);
    if(bounds.x>=bounds.y)return best;
   }else if(dot(P.yz,P.yz)>r*r)return best;
  }
 }
 for(int side=0;side<2;side++){
  float a=side==0?bounds.x:max(gap.y,bounds.x),b=side==0?min(gap.x,bounds.y):bounds.y;
  if(a>=bounds.y)break;
  if(!(b>a))continue;
  vec4 Y=X+K*a;float previous=mouthUnresolvedDistance;mouthUnresolvedDistance=FAR;
  float hit=pmHit(Y.yzw,K.yzw,Y.x,K.x,m,b-a);
  mouthUnresolvedDistance=min(previous,a+mouthUnresolvedDistance);
  if(hit>=b-a)continue;
  if(host&&uWindow[m]==0.){
   vec2 r=mouthLocalEvent(m,Y+hit*K).yz;
   float R=uParams.x*uScaleMap[m].x;
   if(dot(r,r)<=R*R)continue;
  }
  piece=host?4:0;return a+hit;
 }
 return best;
}
void crossCut(int m,int piece,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 int j=m^1;
 vec4 X=glueFour(m,mouthLocalEvent(m,vec4(t,q)),true);
 vec4 K=glueFour(m,mouthLocalFour(m,vec4(kt,v)),true);
 vec4 a=uScaleMap[m],b=uScaleMap[j];
 // Carry the solved constraint through the similarity, without subtracting
 // the moving centre a second time to recover a known fixed cap depth.
 if(piece==2)X.w=uCut[m].x*uCut[m].y;
 X.w=-X.w;K.w=-K.w;
 X*=b.x*a.y;X.x+=uCutClock[m];
 X.x-=mouthClock(j);
 X=mouthWorldFour(j,glueFour(j,X,false));
 K=mouthWorldFour(j,glueFour(j,K,false));
 float speed=length(K.yzw);
 t=X.x;q=center(j)+X.yzw;kt=K.x/speed;v=K.yzw/speed;scale*=speed*a.x*b.y;
 lastBank=j;lastPiece=piece;
}
void innerEntry(int m,inout int chart,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 rayPair=m/2;
 PM F;vec4 X=glueFour(m,pmLocate(m,vec4(t,q),F),true);
 vec4 K=glueFour(m,pmInverse(F,vec4(kt,v)),true),a=uScaleMap[m];
 vec2 er=normalize(X.yz);float speed=length(K.yzw),s=uCut[m].x,k=kappa(m);
 if(uWindow[m]>0.){
  vec2 clock=intoCommon(m,X.x);
  q=vec3(X.yz,-s*k*X.w)/clock.y;v=vec3(K.yz,-s*k*K.w)/speed;
  t=clock.x;kt=K.x/speed;scale*=clock.y*speed;chart=s<0.?1:2;return;
 }
 q=vec3(-s*k*X.w*a.y,-s*HALFPI,atan(er.y,er.x));
 v=vec3(-s*k*K.w,s*dot(er,K.yz),dot(vec2(-er.y,er.x),K.yz))/speed;
 t=X.x*a.y+a.z;kt=K.x/speed;scale*=a.x*speed;chart=3;
}
void flatExit(inout int chart,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 float signFace=chart==1?1.:-1.;
 int m=2*rayPair+(uCut[2*rayPair].x==-signFace?0:1);
 float k=signFace*kappa(m);vec4 a=fromCommon(m,t);
 PM F=pmAt(m,a.y);
 vec4 X=F.z+F.F*glueFour(m,vec4(0.,a.x*vec3(q.xy,k*q.z)),false);
 vec4 K=F.F*glueFour(m,vec4(kt,v.xy,k*v.z),false);
 float speed=length(K.yzw);
 t=X.x;q=X.yzw;kt=K.x/speed;v=K.yzw/speed;scale*=speed/a.x;
 chart=0;lastBank=m;lastPiece=3;
}
// Locate the subdisk boundary on a completed face trajectory. In the
// inertial development its chord is the exact unparameterised geodesic.
bool windowExit(inout int chart,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale,vec4 Z){
 int ch=chart;vec3 x=q,k=v;float tx=t,dt=kt,gain=scale;
 flatExit(ch,x,k,tx,dt,gain);
 int m=lastBank;lastBank=-1;
 vec2 p=mouthLocalEvent(m,vec4(tx,x)).yz,d=mouthLocalFour(m,vec4(dt,k)).yz;
 float R=uWindow[m],a=dot(d,d),b=dot(p,d),c=dot(p,p)-R*R;
 if(c>=-4.e-6*R*R){
  float disc=b*b-a*c;if(b>=0.||disc<=0.)return false;
  float h=max(c,0.)/(-b+sqrt(disc));
  vec4 end=fromCommon(m,Z.x);
  PM F=pmAt(m,end.y);float s=chart==1?1.:-1.;
  vec4 Y=F.z+F.F*glueFour(m,vec4(0.,end.x*vec3(Z.yz,s*kappa(m)*Z.w)),false);
  if(h>dot(Y.yzw-x,k))return false;
  tx+=dt*h;x+=k*h;lastBank=m;
 }
 q=x;v=k;t=tx;kt=dt;scale=gain;chart=0;return true;
}

