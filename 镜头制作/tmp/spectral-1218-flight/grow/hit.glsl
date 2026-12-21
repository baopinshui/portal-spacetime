// Query just the disk in its own inertial development. During braking
// distance to a Fermi plane is signed proper normal distance. During
// growth support_fn = lambda * (R |n_perp| + a).
float sweptDoor(vec4 Y,vec4 D,float limit){
 float a,b; mouthDim=uParams;
 if(!boxInterval(Y.yzw-vec3(0.,0.,5.7),D.yzw,vec3(2.048,2.048,.35),a,b))return FAR;
 a=max(a,(tc(17.)-Y.x)/D.x);
 b=min(min(b,limit),(tc(8.97)-Y.x)/D.x);
 if(a>b)return FAR;
 for(int i=0;i<64;i++){
  if(a>b)return FAR;
  vec4 H=Y+a*D;float beta;
  vec4 E=properEvent(H,beta),V=boostZ(D,-beta);
  vec2 S=bore(E.x);mouthDim=uParams*S.x;
  float dist=diskF(E.yzw);
  vec3 n=diskN(E.yzw);
  float support=2.*length(n.xy)+.048;
  float speed=dot(n,V.yzw)-support*S.y*V.x;
  if(dist<1.8e-6&&speed<0.)return a;
  // z_F'' = -a_proper*k_F^2/N. In the rest part only the
  // support acceleration contributes. Bound both over the clipped slab.
  float k2=D.x*D.x*uInvC*uInvC;
  float curve=k2*(2.95*abs(n.z)+.069*support);
  float discr=speed*speed+2.*curve*max(0.,dist);
  float root=sqrt(discr);
  float stepD=speed<=0.?2.*max(dist,0.)/max(root-speed,1.e-25):(speed+root)/curve;
  a+=max(stepD,2.e-6/(-D.x));
 }
 if(a<b)mouthUnresolvedDistance=min(a,mouthUnresolvedDistance);
 return FAR;
}
float movingDoor(vec4 Y,vec4 D,float end){
 if(Y.x<tc(4.))return FAR;
 float best=end;
 if(Y.x>=tc(17.)){
   mouthDim=uParams;
   float t=mouthHitLocal(Y.yzw-vec3(0.,0.,6.),D.yzw,best);
   if(t<best&&(Y.x+t*D.x)>=tc(17.))best=t;
 }
 if(Y.x>=tc(8.97)&&Y.x+D.x*best<=tc(17.))best=min(best,sweptDoor(Y,D,best));
 if(Y.x+D.x*best<=tc(9.02)){
  mouthDim=.5*uParams;
  vec4 U=liftK(Y,-1),W=liftK(D,-1);
  float d=mouthHitLocal(U.yzw,W.yzw,best);
  if(d<best){
    float p=(U.x+d*W.x)*uInvC;
    if(p>4.&&p<=9./qGamma())best=d;
  }
 }
 return best<end?best:FAR;
}
// The new A hole occupies the outside, the B hole the previously
// formed quotient. A single bounded mouth needs only three lifts.
bool pocketSide(vec4 at){
 float rr=dot(at.yz,at.yz);
 return at.w>0.&&rr<4.&&(rr>1.||at.w<.6*at.x*uInvC);
}
void collarHit(vec4 X,vec4 K,inout float best,inout int m,inout int piece){
 if(X.x<tc(1.))return;
 // Exact bank of departure wins over the float radius when a seam
 // coincides with the edge of a projected disk on the opposite sheet.
 bool seam=lastPiece==1;
 bool inside=lastBank==0?dot(X.yz,K.yz)<0.:dot(X.yz,K.yz)>0.;
 for(int j=-1;j<=1;j++){
  vec4 Y=liftX(X,-j),D=magn(-j)*liftK(K,-j);
  if((!seam||!inside)&&j>=0&&Y.x>=tc(8.)){
   mouthDim=uParams;
   float t=mouthHitLocal(Y.yzw,D.yzw,best);
   if(t<best&&separated(0,Y.x+t*D.x)&&bank(0,Y+t*D)==j&&!pocketSide(X+.5*t*K)){
     best=t;piece=10+j;m=0;
   }
  }
  if(seam&&!inside)continue;
  float t=movingDoor(Y,D,best);
  if(t<best&&bank(1,Y+t*D)==j&&pocketSide(X+.5*t*K)){
    best=t;piece=10+j;m=1;
  }
 }
}
