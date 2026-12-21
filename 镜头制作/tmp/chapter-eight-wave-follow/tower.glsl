// Cover of the interior. Columns are axis coordinate, radius in this
// development, paired exterior epoch relative to the camera, and 2^n.
uniform vec4 uTower[33];

int lastLevel=-1;
vec3 origin(vec4 o){return vec3(o.x,center(0).yz);}
float towerHit(vec3 q,vec3 v,float time,out int layer,out bool mark){
 float best=FAR;layer=-1;mark=false;
 vec4 X=vec4(time,q),K=vec4(-1.,v);
 // Compute the first contact in each normalized mouth chart. Ray
 // parameters, positions and curvature radii scale together.
 for(int i=0;i<33;i++){
  vec4 o=uTower[i];float R=o.y;
  if(R==0.)break;
  vec3 r=q-origin(o);
  float nearX=abs(r.x)-R*.095;
  if(nearX>0.&&(r.x*v.x>=0.||nearX>=best*abs(v.x)))continue;
  vec3 miss=cross(r,v);if(dot(miss,miss)>2.94*R*R)continue;
  vec3 p=transpose(basis(1))*(r/R),d=transpose(basis(1))*v;
  if(i!=lastLevel){
   mouthDim=uParams*.5;
   float hit=mouthHitLocal(p,d,best/R);
   if(hit<best/R&&hit<FAR*.5){
    best=hit*R;layer=i;mark=false;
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
      best=near*R;layer=i;mark=true;
    }
  }
 }
 return best;
}
