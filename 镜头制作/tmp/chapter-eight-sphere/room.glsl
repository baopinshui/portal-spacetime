uniform sampler2D letters;
uniform float roomTime;
const bool clocks=true,pillar=true,labels=true;
const float PI=3.141592653589793,TAU=2.*PI,ROOM=9.,H=8.;
vec2 J(vec2 v){return vec2(-v.y,v.x);}
struct Hit {vec3 p;vec3 v;};
MATERIALS
vec3 finishRoom(int id,vec3 wp,vec3 d){
 float r=length(wp.xy);
 float a=fract(atan(wp.y,wp.x)/TAU+1.);
 vec2 radial=wp.xy/r;
 vec2 dx=dFdx(wp.xy),dy=dFdy(wp.xy);
 float az=(abs(dot(J(radial),dx))+abs(dot(J(radial),dy)))/(TAU*r);
 float dr=fwidth(r),dz=fwidth(wp.z);
 vec2 fw=.55*vec2(id<22?dz:dr,az);
 vec3 c;
 if(id==20)c=walls(wp.z,a,fw);
 else if(id==21)c=column(Hit(wp,d),a,fw);
 else c=disk(id==23,r,a,fw);
 return .78*c;
}