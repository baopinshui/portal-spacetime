// Similarities of the B chart. Same disk, rim, marker material and
// frequency transport as the single-pair solver. Coordinates are relative
// to the observer epoch to preserve the precision of the short throat.
uniform vec4 uLift; // count, repeat distance (zero for dilations), marker rows, side
uniform vec4 uLevels[33],uLiftEntry;
uniform float uLiftPeriod;
bool inDevelopment;
vec4 liftEntry;
vec3 liftOrigin(vec4 o){return center(0)+basis(0)[2]*o.x;}
void liftCandidate(vec4 o,vec3 q,vec3 v,vec4 K,inout float best,inout bool marker){
 vec3 r=q-liftOrigin(o);
 mat3 axes=transpose(basis(1));
 float sc=o.y/uScaleMap[1].x;
 vec3 p=axes*(r/sc),d=axes*v;
 mouthDim=uPairShape[0]*uScaleMap[1].x;
 float radius=mouthDim.x*1.7+mouthDim.y;
 vec3 miss=cross(p,d);
 if(dot(miss,miss)>radius*radius)return;
 float h=mouthHitLocal(p,d,best/sc);
 if(h<FAR*.5&&h*sc<best){best=h*sc;liftEntry=o;marker=false;}
 for(int row=uObjectCount-int(uLift.z);row<uObjectCount;row++){
  vec3 a=p-axes*(obj(row,0).yzw-center(1)),sz=obj(row,5).xyz;
  float lim=best/sc,near=lim;
  if(obj(row,6).w>4.5){
   portalLabelHit(row,a,d,sz,true,vec4(0.,q),K,0.,-1.,near);
  }else{
   float b=dot(a,d),dd=dot(cross(a,d),cross(a,d));
   if(dd>sz.x*sz.x)continue;
   float hit=-b-sqrt(sz.x*sz.x-dd);
   if(hit>0.&&hit<near)acceptObjectHit(row,hit,unit(a+hit*d),a,d,vec4(0.,q),K,0.,-1.,near);
  }
  if(near<lim){best=near*sc;liftEntry=o;marker=true;}
 }
}
float liftHit(vec3 q,vec3 v,vec4 K,out bool marker){
 float best=FAR;marker=false;
 if(uLift.y==0.){
  for(int i=0;i<int(uLift.x);i++)liftCandidate(uLevels[i],q,v,K,best,marker);
  return best;
 }
 // The tail is periodic in space. Clip to its bounding cylinder, then
 // enumerate only the planes in the resulting interval in ray order.
 liftCandidate(uLevels[0],q,v,K,best,marker);
 vec4 base=uLevels[1];
 mat3 axes=transpose(basis(0));
 vec3 r=axes*(q-liftOrigin(base)),d=axes*v;
 float R=base.y*(1.7*uPairShape[0].x+uPairShape[0].y),a=base.y*uPairShape[0].y;
 float h=dot(d.xy,d.xy),b=dot(r.xy,d.xy),w=r.x*d.y-r.y*d.x,disc=R*R*h-w*w;
 if(disc<0.)return best;
 float lo=0.,hi=best;
 if(h>0.){
  float sd=sqrt(disc);
  lo=max(0.,(-b-sd)/h);hi=min(hi,(-b+sd)/h);
 }else if(dot(r.xy,r.xy)>R*R)return best;
 if(hi<lo)return best;
 float l=r.z+d.z*lo,u=r.z+d.z*hi;
 float low=max(0.,ceil((min(l,u)-a)/uLift.y)),high=floor((max(l,u)+a)/uLift.y);
 for(int j=0;j<uBudget&&float(j)<=high-low;j++){
  float n=d.z>0.?low+float(j):high-float(j);
  float z=n*uLift.y;
  if(sign(d.z)*(z-r.z)>a+best*abs(d.z))break;
  vec4 o=base;o.x+=z;o.z+=n*uLiftPeriod;
  liftCandidate(o,q,v,K,best,marker);
 }
 return best;
}
