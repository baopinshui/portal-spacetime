// Room and furniture are stationary. Null rays and the lamp's shadow rays
// reuse the same triangle BVH; distances inside the BVH are in desk units.
Hit straight(vec3 x,vec3 p,float pt){
 float s=outerHit(x.xy,p.xy);
 int id=WALL;
 if(p.z!=0.){
   float t=((p.z>0.?H:0.)-x.z)/p.z;
   if(t<s){s=t;id=p.z>0.?TOP:FLOOR;}
 }
 if(pillar){
   float a=dot(p.xy,p.xy),b=dot(x.xy,p.xy);
   float l=det2(x.xy,p.xy),D=a-l*l;
   if(b<0. && D>=0.){
     float t=(dot(x.xy,x.xy)-1.)/(-b+sqrt(D));
     if(t>=0. && t<s){s=t;id=SIDE;}
   }
 }
 if(deskOn){
   float limit=s/deskUnit;
   int f=meshHit(0,toLocal(x),deskAxes*p,limit,deskUV);
   if(f>=0){id=DESK+f;s=limit*deskUnit;}
 }
 if(seatOn){
   float limit=s/seatUnit;vec2 uv;
   int f=meshHit(seatRoot,seatLocal(x),seatAxes*p,limit,uv);
   if(f>=0){id=DESK+f;s=limit*seatUnit;deskUV=uv;seatRay=true;}
 }
 return Hit(x+s*p,p,pt*s,id);
}

// Dense RK position in local mesh coordinates. The chord and the two
// interior Bezier control offsets bound the whole step, not just its ends.
struct Arc {vec3 o; vec3 a; vec3 b; vec3 c;};
vec3 arcAt(Arc s,float t){return s.o+t*(s.a+t*(s.b+t*s.c));}
float poly(vec4 q,float t){return q.x+t*(q.y+t*(q.z+t*q.w));}
float slope(vec4 q,float t){return q.y+t*(2.*q.z+3.*q.w*t);}
// Work on one monotone interval of the plane-distance polynomial.
// Fit the starting slope and both endpoints, then correct its quadratic
// root for the cubic remainder. No geodesic step is taken here.
float planeRoot(vec4 q,float l,float r,float g,float e){
 if(g==0.)return l;
 if(e==0.)return r;
 float b=(r-l)*slope(q,l),a=e-g-b;
 float delta=b*b-4.*g*a;
 float u=-2.*g/(b+sign(e-g)*sqrt(delta)),t=mix(l,r,u);
 for(int i=0;i<2;i++){
   float f=poly(q,t),v=slope(q,t),den=v*v-f*(q.z+3.*t*q.w);
   if(den!=0.)t-=f*v/den;
 }
 return t;
}
void curveFace(Arc s,int faceID,inout float limit,inout int id){
 vec3 v=face(faceID).xyz,u=face(faceID+1).xyz,w=face(faceID+2).xyz;
 vec3 n=cross(u,w);
 vec4 q=vec4(dot(n,s.o-v),dot(n,s.a),dot(n,s.b),dot(n,s.c));
 float d0=q.y,d1=q.y+q.z*limit,d2=slope(q,limit);
 float g=q.x,e=poly(q,limit);
 // Bernstein coefficients of the derivative have a common sign on most steps.
 float p1=limit,p2=limit;
 if(min(min(d0,d1),d2)<0. && max(max(d0,d1),d2)>0.){
   float D=q.z*q.z-3.*q.w*q.y;
   if(D>0.){
     float k=-q.z-(q.z<0.?-1.:1.)*sqrt(D);
     float t1=q.y/k,t2=q.w!=0.?k/(3.*q.w):limit;
     if(t1>0.&&t1<limit)p1=t1;
     if(t2>0.&&t2<limit){p2=max(t2,p1);p1=min(t2,p1);}
   }
 }
 float l=0.;
 for(int i=0;i<3;i++){
   float r=i==0?p1:i==1?p2:limit;
   float b=r==limit?e:poly(q,r);
   if((g<=0.&&b>=0.)||(g>=0.&&b<=0.)){
     float t=planeRoot(q,l,r,g,b);
     if(t>=l&&t<=r&&t<limit){
       vec3 h=arcAt(s,t)-v;
       float nn=dot(n,n);
       vec2 uv=vec2(dot(cross(h,w),n),dot(cross(u,h),n));
       if(uv.x>=0.&&uv.y>=0.&&uv.x+uv.y<=nn){
         limit=t;id=faceID;deskUV=uv/nn;return;
       }
     }
   }
   if(r==limit)break;
   l=r;g=b;
 }
}
int curveHit(int base,Arc s,inout float limit){
 vec3 chord=s.a+s.b+s.c;
 vec3 pad=max(abs(s.b+s.c),abs(s.b+2.*s.c))/3.;
 vec3 inv=safeInverse(chord);
 if(!box(s.o,inv,node(2*base).xyz-pad,node(2*base+1).xyz+pad,limit))return -1;
 int stack[40];stack[0]=base;int top=1,id=-1;
 while(top>0){
   int ix=stack[--top];vec4 a=node(2*ix),b=node(2*ix+1);
   if(!box(s.o,inv,a.xyz-pad,b.xyz+pad,limit))continue;
   int child=int(a.w);
   if(child>=0){stack[top++]=child;stack[top++]=int(b.w);continue;}
   int start=-child-1;
   for(int j=0;j<int(b.w);j++)curveFace(s,5*(start+j),limit,id);
 }
 return id;
}
Hit curved(vec3 x,vec3 p,float pt){
 float total=0.;
 vec4 y=vec4(x.xy,p.xy);
 float z=x.z,pz=p.z,cz=pz*pz-pt*pt;
 float r2=dot(y.xy,y.xy);
 bool core=r2<1. || (r2==1. && dot(y.xy,y.zw)<0.);
 for(int i=0;i<224;++i){
   float h=quality*.18*sqrt(max(1.,r2)/(dot(y.zw,y.zw)+pz*pz));
   int plane=0;
   float limit=pz>0.?H:0.;
   if(pz!=0. && abs(limit-z)<=h*abs(pz)){
     h=(limit-z)/pz;
     plane=pz>0.?TOP:FLOOR;
   }
   Segment s=advance(y,h,cz,core);
   float r1=dot(s.end.xy,s.end.xy);
   float b=2.*h*dot(y.xy,y.zw),v=2.*h*dot(s.end.xy,s.end.zw);
   float u=2.;int boundary=0;
   if(r1>=ROOM*ROOM){
     u=crossing(r2-ROOM*ROOM,r1-ROOM*ROOM,b,v,1.);
     boundary=WALL;
   }
   if(core?r1>=1.:(r1<=1.||(b<0. && v>0. && r2<1.25))){
     float q=crossing(r2-1.,r1-1.,b,v,core?1.:-1.);
     if(q<u){u=q;boundary=SIDE;}
   }
   if(deskOn||seatOn){
     float t=min(u,1.);
     int faceID=-1;
     for(int object=0;object<2;object++){
       bool moving=object==1;
       if(moving?!seatOn:!deskOn)continue;
       int base=moving?seatRoot:0;
       float metres=moving?seatUnit:deskUnit;
       mat3 axes=moving?seatAxes:deskAxes;
       float za=(z-(moving?seatOrigin.z:deskAnchor.z))/metres,zb=za+t*h*pz/metres;
       if(max(za,zb)<node(2*base).z||min(za,zb)>node(2*base+1).z)continue;
       vec2 a=s.a.xy,m=s.bc.xy,d=s.d.xy;
       Arc seg=Arc(axes*(vec3(y.xy,z)-(moving?seatOrigin:deskAnchor))/metres,
           axes*vec3(a,h*pz)/metres,axes*vec3(m-1.5*a-.5*d,0.)/metres,
           axes*vec3((a-m+d)*(2./3.),0.)/metres);
       int f=curveHit(base,seg,t);
       if(f>=0){faceID=f;seatRay=moving;}
     }
     if(faceID>=0){
       vec4 q=dense(s,t);
       return Hit(vec3(q.xy,z+t*h*pz),normalize(vec3(q.zw,pz)),pt*(total+t*h),DESK+faceID);
     }
   }
   if(boundary!=0 && u<=1.){
     y=dense(s,u);total+=h*u;z+=h*u*pz;
     if(boundary==WALL || (!core && pillar))
       return Hit(vec3(y.xy,z),normalize(vec3(y.zw,pz)),pt*total,boundary);
     core=!core;y.xy=normalize(y.xy);r2=1.;
     if(plane!=0 && u==1.)z=limit;
     else continue;
   }else{
     y=s.end;r2=r1;total+=h;z=plane==0?z+h*pz:limit;
   }
   if(plane!=0)return Hit(vec3(y.xy,z),normalize(vec3(y.zw,pz)),pt*total,plane);
 }
 return Hit(vec3(y.xy,z),vec3(y.zw,pz),pt*total,-1);
}