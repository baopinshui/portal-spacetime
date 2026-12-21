// The world tube is stationary outside |t|<15. Clip to a bounded
// slab before solving for contact with the moving support plane.
float localAperture(vec4 Y,vec4 D,float limit,bool after){
 float s=after?1.:-1.,first=Y.x*uInvC;
 if(after&&first<2.45)return FAR;
 float a,b;
 if(!boxInterval(Y.yzw-vec3(0.,0.,s*1.6),D.yzw,vec3(2.048,2.048,1.25),a,b))return FAR;
 b=min(b,limit);
 if(a>b)return FAR;
 float lo=(Y.x+a*D.x)*uInvC,hi=(Y.x+b*D.x)*uInvC;
 float best=limit;
 if((after?lo:-hi)>=15.){
   mouthDim=uParams;
   float h=mouthHitLocal(Y.yzw-vec3(0.,0.,s*2.8),D.yzw,limit);
   if(h<limit&&s*(Y.x+h*D.x)*uInvC>=15.)best=h;
 }
 if((after?hi:-lo)>=15.)return best<limit?best:FAR;
 float border=(tc(s*15.)-Y.x)/D.x;
 if(after){
   a=max(a,border);
   b=min(b,(tc(2.45)-Y.x)/D.x);
 }else b=min(b,border);
 b=min(b,best);
 if(a>b)return best<limit?best:FAR;
 float w=D.x*uInvC;
 for(int i=0;i<96;i++){
  if(a>b)break;
  float beta;
  vec4 P=properEvent(Y+a*D,beta),K=boostZ(D,-beta);
  if(after&&!separated(1,P.x))break;
  vec2 u=atLocal(1,P.x);
  mouthDim=uParams*u.x;
  float d=diskF(P.yzw);
  vec3 n=diskN(P.yzw);
  float support=2.*length(n.xy)+.048;
  float v=dot(n,K.yzw)-support*u.y*K.x;
  if(abs(d)<1.8e-6&&v<0.)return a;
  if(d< -1.8e-6)break;
  // Acceleration and changing radius have disjoint support. In a
  // braking arc z_F''=-a_F*K_F^2/(1+a_F*z_F); during growth
  // k''=HA*(pi/(8*s_B))^2*cos(pi*x).
  float curve=w*w*(.4*abs(n.z)+.064*support);
  float root=sqrt(v*v+2.*curve*max(d,0.));
  float stepD=v<=0.?2.*max(d,0.)/max(root-v,1.e-30):(v+root)/curve;
  a+=max(stepD,1.e-6/(-D.x));
  if(i==95&&a<b)mouthUnresolvedDistance=min(a,mouthUnresolvedDistance);
 }
 return best<limit?best:FAR;
}
void collarHit(vec4 X,vec4 K,inout float best,inout int m,inout int piece){
 if(X.x*uInvC<1.)return;
 // The sheet cannot change before the next cut. Exactly on a cut,
 // the outgoing tangent selects its side, even when the floating point
 // boost places the starting point a few ulps across the interface.
 bool inside=pocketSide(X);
 if(lastPiece==1)inside=lastBank==0?dot(X.yz,K.yz)<0.:dot(X.yz,K.yz)>0.;
 if(lastPiece==6)inside=lastBank==0?K.w>0.:K.w<VEL*uInvC*K.x;
 mouthDim=uParams;
 for(int j=-1;j<=1;j++){
   vec4 Y=liftX(X,-j),D=ratioG(-j)*liftK(K,-j);
   if(!inside&&j>=0&&separated(0,Y.x)){
     mouthDim=uParams;
     float t=mouthHitLocal(Y.yzw,D.yzw,best);
     if(t<best&&separated(0,Y.x+t*D.x)&&bank(0,Y+t*D)==j){
       best=t;piece=10+j;m=0;
     }
   }
   if(!inside)continue;
   float t=localAperture(Y,D,best,true);
   if(t<best&&bank(1,Y+t*D)==j){
     best=t;piece=10+j;m=1;
   }
 }
}
