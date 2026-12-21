// Analytic exterior intersections with the Born-stationary checkerboard and its supports.
// ct and Y use the same metre convention as the portal renderer.
const float shotCt0=1.00001554, shotHorizon=-28.17714275;
void shotSupportCandidate(int row,float hit,vec3 normal,vec3 center,vec3 halfSize,bool plane,
                          vec4 X,vec4 K,inout float best){
  if(!(hit>epsGeo() && hit<best))return;
  vec4 e=X+K*hit;
  float ct=e.x+5.*uEpochSeconds-shotCt0,dy=e.z-shotHorizon;
  float rho=dy, sh=0.,ch=1.;
  if(ct>0.){
    if(dy<=ct)return;
    rho=sqrt((dy-ct)*(dy+ct));sh=ct/rho;ch=dy/rho;
  }
  vec3 p=vec3(e.y-center.x,rho+shotHorizon-center.y,e.w-center.z);
  if(!plane && any(greaterThan(abs(p),halfSize+vec3(.00025))))return;
  vec3 d=vec3(K.y,ch*K.z-sh*K.x,K.w);
  nearestRow=row;nearestPosition=p;nearestNormal=normal;nearestDirection=d;nearestReading=0.;
  shotSupportU=vec4(ch,0.,sh,0.);best=hit;
}
void shotSupportY(int row,float sy,vec3 n,vec3 center,vec3 h,bool plane,vec4 X,vec4 K,inout float best){
  float ct=X.x+5.*uEpochSeconds-shotCt0,dy=X.z-shotHorizon,rho=sy-shotHorizon;
  if(K.z!=0.){
    float t=(sy-X.z)/K.z;
    if(ct+t*K.x<=0.)shotSupportCandidate(row,t,n,center,h,plane,X,K,best);
  }
  vec2 roots=quadraticRoots((K.z-K.x)*(K.z+K.x),dy*K.z-ct*K.x,(dy-rho)*(dy+rho)-ct*ct);
  for(int j=0;j<2;j++){
    float t=roots[j];
    if(t<best && ct+t*K.x>=0.)shotSupportCandidate(row,t,n,center,h,plane,X,K,best);
  }
}
void shotSupport(int row,int shape,vec3 center,vec3 h,vec4 X,vec4 K,inout float best){
  if(shape==4){shotSupportY(row,center.y,vec3(0,1,0),center,h,true,X,K,best);return;}
  for(int j=0;j<2;j++){
    float signFace=2.*float(j)-1.;
    shotSupportY(row,center.y+signFace*h.y,vec3(0,signFace,0),center,h,false,X,K,best);
    if(K.y!=0.)shotSupportCandidate(row,(center.x+signFace*h.x-X.y)/K.y,vec3(signFace,0,0),center,h,false,X,K,best);
    if(K.w!=0.)shotSupportCandidate(row,(center.z+signFace*h.z-X.w)/K.w,vec3(0,0,signFace),center,h,false,X,K,best);
  }
}
