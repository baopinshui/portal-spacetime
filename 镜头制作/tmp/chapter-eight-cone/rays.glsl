
// Two copies of a straight taper are sewn along the sloping rim.
// Chart q = (transverse horizontal, height above the axis, distance from A).
uniform vec3 cam0, fw, side, top, gate0, gate1;
uniform vec2 resolution, deskAxis;
uniform float focalTan, station, cy0, zDesk;
out vec4 result;
const float A=2.16,B=.96,L=2.827433388,M=(B-A)/L,INF=1.e5,D=.50;

vec3 roomVector(vec3 p){return vec3(mat2(deskAxis,vec2(-deskAxis.y,deskAxis.x))*p.xy,p.z);}
vec3 originRoom(vec3 p){return roomScale*roomVector(p)+vec3(0.,cy0,zDesk);}
vec3 basis3(vec3 v,int endID){return endID==0?v.xzy:vec3(-v.x,v.z,-v.y);}
vec3 unbasis(vec3 v,int endID){return endID==0?v.xzy:vec3(-v.x,-v.z,v.y);}
vec3 hub(int i){return i==0?gate0:gate1;}
float cap(int i){return i==0?0.:L;}
vec3 chart(vec3 o,int i){return basis3(o-hub(i),i)+vec3(0.,0.,cap(i));}
vec3 coord(vec3 q,int i){return hub(i)+unbasis(q-vec3(0.,0.,cap(i)),i);}
// Analytic first intersection with the same 4x4 checker cube represented by the exterior meshes.
bool body(vec3 q,vec3 v,float leg,out vec3 rgb){
  vec3 rel=q-vec3(0.,0.,station);
  if(abs(rel.z)>D+abs(leg*v.z))return false;
  vec3 rcp=1./v;
  vec3 a=(-vec3(D)-rel)*rcp,b=(vec3(D)-rel)*rcp;
  vec3 lo=min(a,b),hi=max(a,b);
  float t=max(lo.x,max(lo.y,lo.z)),h=min(hi.x,min(hi.y,hi.z));
  if(t>h||t>leg||t<0.)return false;
  vec3 normal=lo.x==t?vec3(-sign(v.x),0.,0.):lo.y==t?vec3(0.,-sign(v.y),0.):vec3(0.,0.,-sign(v.z));
  vec3 hit=rel+t*v;
  vec2 uv=lo.x==t?hit.yz:lo.y==t?hit.zx:hit.xy;
  vec2 ij=floor((uv+.5)*4.);
  vec3 albedo=mod(ij.x+ij.y,2.)>.5?vec3(.99,.79,.35):vec3(.57,.37,.115);
  // Carry an orthonormal frame along the traversing cube, with the two rim lights evaluated at the ends.
  vec3 radiance=vec3(0.);
  float progress=smoothstep(0.,L,station+hit.z);
  for(int i=0;i<2;i++){
    vec3 n=roomVector(unbasis(normal,i)),view=-roomVector(unbasis(v,i));
    vec3 surface=originRoom(hub(i)+unbasis(vec3(hit.xy,i==0?min(station+hit.z,0.):max(station+hit.z-L,0.)),i));
    float key,shine;areaLight(surface,n,view,18.,key,shine);
    vec3 fill=vec3(.81,.88,1.)*(.38+.23*max(n.z,0.));
    radiance+=(i==0?1.-progress:progress)*(pow(albedo,vec3(2.2))*(fill+vec3(1.,.80,.58)*1.23*key)+vec3(1.,.76,.5)*shine*.035);
  }
  rgb=pow(1.-exp(-1.08*radiance),vec3(1./2.2));
  return true;
}
// The desk is ray traced using the same BVH, textures and lamp as the primary view.
vec3 outside(vec3 o,vec3 v){
  if(v.z<0.){
    float dt=(.055-o.z)/v.z;
    vec2 xy=(o+dt*v).xy-vec2(.65,1.);
    float s=xy.y+L*.5;
    if(dt>=0.&&s>=0.&&s<=L&&abs(xy.x)<=A+M*s){
      float r=max(abs(s-station),abs(xy.x));
      if(abs(r-D)<.016)return vec3(.04,.42,.55);
      if(r<D)return vec3(.83,.86,.825);
      if(s<.0255)return vec3(.82,.51,.016);
      if(s>L-.0255)return vec3(.0,.53,.75);
      
      
      return vec3(.91,.898,.825);
    }
  }
  return deskColor(originRoom(o),roomVector(v));
}
vec3 crossing(int first,vec3 at,vec3 direction){
 vec3 q=chart(at,first),v=basis3(direction,first),rgb;
 q.z=cap(first);
 bool front=true;
 // A cut through the axis has a straight boundary. The axial exit is
 // decided before solving the quadratic, so the flat central path is exact.
 for(int hop=0;hop<48;hop++){
   int j=v.z>0.?1:0;
   float ez=cap(j)-q.z,rr=j==0?A:B;
   vec2 footprint=q.xy*v.z+ez*v.xy;
   bool exits=dot(footprint,footprint)<=rr*rr*v.z*v.z;
   float t;
   if(exits)t=ez/v.z;
   else{
     float r=A+M*q.z,dr=M*v.z;
     float aa=dot(v.xy,v.xy)-dr*dr;
     float bb=dot(q.xy,v.xy)-dr*r;
     float c=dot(q.xy,q.xy)-r*r;
     if(hop>0)t=-2.*bb/aa;
     else{
       float rad=sqrt(bb*bb-aa*c);
       t=bb>0.?-c/(rad+bb):(rad-bb)/aa;
     }
   }
   if(front && body(q,v,t,rgb))return rgb;
   q+=t*v;
   if(exits){
      q.z=cap(j);
      vec3 dir=unbasis(v,j);
      if(!front)dir.y=-dir.y;
      if(front&&body(q,v,INF,rgb))return rgb;
      return outside(coord(q,j),dir);
   }
   // Exact change of chart: retain tangent components, reverse only the conormal.
   vec3 normal=normalize(vec3(normalize(q.xy),-M));
   v=reflect(v,normal);
   front=!front;
 }
 return vec3(1.,0.,1.);
}
void main(){
 vec2 uv=(2.*gl_FragCoord.xy-resolution)/resolution.y;
 vec3 ray=normalize(fw+focalTan*(uv.x*side+uv.y*top));
 result=vec4(0.);
 if(ray.y<=0.)return;
 int j=ray.x<0.?0:1;
 vec3 center=hub(j);
 float hit=(center.y-cam0.y)/ray.y;
 vec3 p=cam0+ray*hit;
 float radius=j==0?A:B;
 vec2 h=p.xz-center.xz;
 if(dot(h,h)>(radius+.035)*(radius+.035))return;
 if(dot(h,h)>radius*radius)p.xz=center.xz+normalize(h)*radius;
 result=vec4(crossing(j,p,ray),1.);
}