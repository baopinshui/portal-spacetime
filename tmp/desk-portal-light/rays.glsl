uniform vec3 mouths[2],normals[2],cubeCentre;
uniform vec2 turn;
uniform float aperture,halfBox;
uniform highp sampler2D boundsTex,trisTex;
uniform vec4 coilPose;
uniform vec3 coilPivot;
uniform int coilRoot;
uniform int rimRoot;
uniform vec3 referenceN;
uniform float rimScale;
const float noHit=1e25;
vec3 rot(vec3 v,int i){
  float s=i==0?turn.y:-turn.y;
  return vec3(turn.x*v.x-s*v.y,s*v.x+turn.x*v.y,v.z);
}
vec3 across(vec3 p,int i){return mouths[1-i]+rot(p-mouths[i],i);}
vec4 fetchCell(highp sampler2D t,int i){return texelFetch(t,ivec2(i%2048,i/2048),0);}
bool staticBlock(vec3 o,vec3 d,float farT,int root){
  vec3 inv=1./mix(d,vec3(1e-20),lessThan(abs(d),vec3(1e-20)));
  int i=root,end=int(fetchCell(boundsTex,2*root+1).w);
  while(i<end){
    vec4 lo=fetchCell(boundsTex,2*i),hi=fetchCell(boundsTex,2*i+1);
    vec3 a=(lo.xyz-o)*inv,b=(hi.xyz-o)*inv,m=min(a,b),M=max(a,b);
    if(max(max(max(m.x,m.y),m.z),0.)>min(min(min(M.x,M.y),M.z),farT)){i=int(hi.w);continue;}
    if(lo.w>=0.){
      int first=int(lo.w);
      for(int j=0;j<5;j++){
        vec4 v=fetchCell(trisTex,3*(first+j));
        vec3 e1=fetchCell(trisTex,3*(first+j)+1).xyz,e2=fetchCell(trisTex,3*(first+j)+2).xyz;
        vec3 h=cross(d,e2),s=o-v.xyz;float det=dot(e1,h);
        if(abs(det)>1e-10){
          float u=dot(s,h)/det;
          vec3 q=cross(s,e1);float w=dot(d,q)/det,t=dot(e2,q)/det;
          if(u>=0.&&w>=0.&&u+w<=1.&&t>0.0002*roomScale&&t<farT)return true;
        }
        if(v.w>.5)break;
      }
    }
    i++;
  }
  return false;
}
bool fixedBlock(vec3 o,vec3 d,float t){
  if(staticBlock(o,d,t,0))return true;
  vec3 p=coilPivot+(o-coilPose.xyz-coilPivot)/coilPose.w;
  return staticBlock(p,d,t/coilPose.w,coilRoot);
}
vec3 rimAxes(vec3 x,vec3 n){
  return vec3(-referenceN.y,referenceN.x,0.)*dot(x,vec3(-n.y,n.x,0.))
         +referenceN*dot(x,n)+vec3(0.,0.,x.z);
}
bool rimBlock(vec3 o,vec3 d,float t){
  float radius=aperture*(1.+.053/1.21);
  for(int i=0;i<2;i++){
    vec3 q=o-mouths[i],n=normals[i];
    vec3 near=q+d*clamp(-dot(q,d),0.,t);
    if(dot(near,near)>radius*radius)continue;
    float thick=aperture*.053/1.21,h=dot(q,n),speed=dot(d,n);
    if(min(h,h+t*speed)>thick||max(h,h+t*speed)<-thick)continue;
    vec3 local=coilPivot+rimAxes(q,n)/rimScale;
    if(staticBlock(local,rimAxes(d,n),t/rimScale,rimRoot))return true;
  }
  return false;
}
// Intersect the two clipped parts in the cube's original body frame.
bool piece(vec3 o,vec3 d,float t,int side){
  if(side==1){o=across(o,1);d=rot(d,1);}
  vec3 n=normals[0],u=vec3(-n.y,n.x,0.),p=o-cubeCentre;
  vec3 p0=vec3(dot(p,u),dot(p,n),p.z),v=vec3(dot(d,u),dot(d,n),d.z);
  vec3 inv=1./mix(v,vec3(1.e-20),lessThan(abs(v),vec3(1.e-20)));
  vec3 a=(-halfBox-p0)*inv,b=(halfBox-p0)*inv,l=min(a,b),h=max(a,b);
  float nearT=max(.00005*roomScale,max(l.x,max(l.y,l.z))),farT=min(t,min(h.x,min(h.y,h.z)));
  if(farT<=nearT)return false;
  float signD=side==0?1.:-1.;
  return max(signD*dot(o+d*nearT-mouths[0],n),signD*dot(o+d*farT-mouths[0],n))>0.;
}
bool cubeBlocked(vec3 o,vec3 d,float t){return halfBox>0.&&(piece(o,d,t,0)||piece(o,d,t,1));}
float hitMouth(vec3 o,vec3 d,int i){
  vec3 q=mouths[i]-o;float den=dot(d,normals[i]);
  if(abs(den)<1e-8)return noHit;
  float t=dot(q,normals[i])/den;
  if(t<=.000015*roomScale)return noHit;
  vec3 r=d*t-q;return dot(r,r)<aperture*aperture?t:noHit;
}
// Verify the unfolded source image by following each segment in order.
bool imagePath(vec3 o,vec3 d,float lengthToLight,int entry,int order){
  float remaining=lengthToLight;
  for(int hop=0;hop<4;hop++){
    float a=hop>0&&entry==1?noHit:hitMouth(o,d,0),b=hop>0&&entry==0?noHit:hitMouth(o,d,1),t=min(a,b);
    if(hop==order){
      return t>=remaining&&!cubeBlocked(o,d,remaining)&&!rimBlock(o,d,remaining)&&!fixedBlock(o,d,remaining);
    }
    if(t>=remaining||(entry==0?a>b:b>a))return false;
    if(cubeBlocked(o,d,t)||rimBlock(o,d,t)||fixedBlock(o,d,t))return false;
    o=across(o+d*t,entry);d=rot(d,entry);remaining-=t;
  }
  return false;
}
void barSample(vec3 n,vec3 v,float gloss,vec3 l,vec3 last,float dist,float visibility,inout float key,inout float shine){
  float cosine=max(dot(n,l),0.),alignment=dot(-last,aim);
  float beam=max(alignment,0.)*smoothstep(-.22,.55,last.z*.76+alignment*.24);
  float incoming=beam*14.8/(2.+dist*dist/(roomScale*roomScale))*visibility;
  key+=incoming*cosine;
  shine+=incoming*smoothstep(0.,.055,cosine)*pow(max(dot(n,normalize(l+v)),0.),gloss);
}
// A segment from p to any point on the source line must lie in its
// circumscribed cone. This bound rejects source images missed by the whole bar.
bool barCanCross(vec3 p,vec3 a,vec3 b,int entry){
  vec3 m=mouths[entry],n=normals[entry];
  float da=dot(a-p,n),db=dot(b-p,n),num=dot(m-p,n);
  if(da*db<=0.)return true;
  float ta=num/da,tb=num/db;
  if(max(ta,tb)<0.||min(ta,tb)>1.)return false;
  vec3 x=p+(a-p)*ta-m,y=p+(b-p)*tb-m,span=y-x;
  vec3 near=x+span*clamp(-dot(x,span)/max(dot(span,span),1e-20),0.,1.);
  return dot(near,near)<=aperture*aperture;
}
