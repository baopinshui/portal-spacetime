// Q has a timelike translation. In the local development at the current
// host plane the next stationary lifts are identical, separated by 5.38 m.
uniform vec4 uShot; // local time, x_B, R_B, t_A(s)
const float pitchX=5.38,period=18.,clockOrigin=31.10;
vec3 origin(vec4 o){return vec3(o.x,center(0).yz);}
vec4 host(float t){return vec4(center(0).x,2.,t,1.);}
float setback(float age){
 if(age>=2.1)return pitchX;
 float y=5.4-age*(5.4/2.1),u=y/.95;
 return (4.925-(y>=.95?y-.475:.95*u*u*u*u*(2.5+u*(-3.+u))))*(5.38/4.925);
}
vec4 priorB(float t){return vec4(center(0).x+setback(-t),1.,2.*t-clockOrigin,-1.);}
void testB(vec4 o,vec3 q,vec3 v,float time,bool allowBody,inout float best,inout vec4 rowB,inout bool mark){
  float R=o.y;
  vec4 X=vec4(time,q),K=vec4(-1.,v);
  vec3 r=q-origin(o);
  float nearX=abs(r.x)-R*.095;
  if(nearX>0.&&(r.x*v.x>=0.||nearX>=best*abs(v.x)))return;
  vec3 miss=cross(r,v);if(dot(miss,miss)>2.94*R*R)return;
  vec3 p=transpose(basis(1))*(r/R),d=transpose(basis(1))*v;
  if(allowBody){
   mouthDim=uParams*.5;
   float hit=mouthHitLocal(p,d,best/R);
   if(hit<best/R&&hit<FAR*.5){
    best=hit*R;rowB=o;mark=false;
   }
  }
  // The same two sided signs and cap balls as the exterior scene.
  for(int j=0;j<3;j++){
    vec3 a=p-(j==2?vec3(0.,1.395,0.):vec3(j==0?1.265:-1.265,0.,0.));
    float b=dot(a,d),dd=dot(cross(a,d),cross(a,d));
    if(dd>(j==2?.102:.009025))continue;
    int row=uObjectCount-3+j;
    float lim=best/R,near=lim;
    if(j==2){
      portalLabelHit(row,a,d,vec3(.19,.25,.05),true,X,K,0.,-1.,near);
    }else{
      float root=sqrt(.009025-dd),hit=-b-root;
      if(hit<=0.)hit=-b+root;
      if(hit>0.&&hit<near)acceptObjectHit(row,hit,unit(a+hit*d),a,d,X,K,0.,-1.,near);
    }
    if(near<lim){
      best=near*R;rowB=o;mark=true;
    }
  }
}
void train(vec3 q,vec3 v,float time,inout float best,inout vec4 rowB,inout bool mark){
 if(uShot.x>0.){
    vec4 nearB=vec4(uShot.y,uShot.z,uShot.w,1.);
    testB(nearB,q,v,time,!(lastB&&entered.x==nearB.x),best,rowB,mark);
 }
 // Intersect the bounding cylinder of all stationary lifts, then visit
 // planes in ray order. No outermost hand-placed door or far end-cap.
 vec3 r=q-center(0);
 float h=dot(v.yz,v.yz),b=dot(r.yz,v.yz),cross2=r.y*v.z-r.z*v.y;
 float disc=11.56*h-cross2*cross2;
 if(disc<0.)return;
 float sd=sqrt(disc),lo=max(0.,(-b-sd)/h),hi=min(best,(-b+sd)/h);
 if(hi<lo)return;
 float l=r.x+v.x*lo,u=r.x+v.x*hi;
 int a=max(0,int(ceil((min(l,u)-.195)/pitchX)));
 int z=int(floor((max(l,u)+.195)/pitchX));
 int stepN=v.x>0.?1:-1;
 for(int j=0;j<=z-a;j++){
    int n=v.x>0.?a+j:z-j;
    float x=float(n)*pitchX;
    if(float(stepN)*(x-r.x)>.195+best*abs(v.x))break;
    vec4 o=vec4(center(0).x+x,2.,uShot.x+float(n)*period,1.);
    testB(o,q,v,time,!(lastB&&entered.x==o.x),best,rowB,mark);
 }
}
