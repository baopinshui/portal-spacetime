layout(std430,binding=2) readonly buffer Nodes { vec4 nodes[]; };
layout(std430,binding=3) readonly buffer Positions { vec4 points[]; };
layout(std430,binding=4) readonly buffer Labels { vec4 labels[]; };
layout(std430,binding=5) readonly buffer Stress { vec4 fields[]; };
uniform int roots[5];
uniform vec3 lead;
uniform bool preFlight;
uniform float phase,spanInv,stressPhase;
const float invC=1./299792458.;
vec3 gelN,gelD;float vm=0.;
vec3 positionAt(int i,float s){return mix(points[i].xyz,points[i+3].xyz,s);}
vec3 labelAt(int i,float s){return mix(labels[i].xyz,labels[i+3].xyz,s);}
bool query(int c,vec3 p,vec3 d,float path,inout float limit){
 int node=roots[c];if(node<0)return false;
 int end=int(nodes[3*node+2].z);
 vec3 inv=1./mix(d,vec3(1.e-30),equal(d,vec3(0.)));
 bool hit=false;
 float s=phase-path*(invC*spanInv);
 while(node<end){
    vec3 l=nodes[3*node].xyz,u=nodes[3*node+1].xyz;
    vec3 data=nodes[3*node+2].xyz;
    vec3 a=(l-p-2.e-6)*inv,b=(u-p+2.e-6)*inv;
    vec3 mn=min(a,b),mx=max(a,b);
    if(max(0.,max(mn.x,max(mn.y,mn.z)))>min(limit,min(mx.x,min(mx.y,mx.z)))){node=int(data.z);continue;}
    node++;
    int first=int(data.x)*6,last=first+int(data.y)*6;
    for(int i=first;i<last;i+=6){
      float radius=labels[i].w;
      if(radius>0.){
         vec3 r=p-positionAt(i+2,s);
         float k=dot(r,d),j=dot(d,d),disc=k*k-j*(dot(r,r)-radius*radius);
         if(disc<0.)continue;
         float t=(-k-sqrt(disc))/j;if(t<=0.||t>=limit)continue;
         hit=true;limit=t;gelN=unit(r+t*d);gelD=unit(d);vm=0.;continue;
      }
      vec3 x=positionAt(i,s),ab=positionAt(i+1,s)-x,ac=positionAt(i+2,s)-x;
      vec3 h=cross(d,ac),r=p-x;
      float det=dot(ab,h);
      if(det==0.)continue;
      float v=dot(h,r)/det;if(v<0.||v>1.)continue;
      vec3 j=cross(r,ab);
      float w=dot(j,d)/det;if(w<0.||v+w>1.)continue;
      float t=dot(j,ac)/det;if(t<=0.||t>=limit)continue;
      float k=1.-v-w;
      vec3 lab=labelAt(i,s)*k+labelAt(i+1,s)*v+labelAt(i+2,s)*w;
      if(!rmValid(c,vec4(lab,0.),p+d*t))continue;
      vm=mix(fields[i].y,fields[i+3].y,stressPhase);
      hit=true;limit=t;
      vec3 scale=vec3(1.);
      if(c==4){float b=uParams.y-uParams.z*cos(lab.x/uParams.z);scale=vec3(1.,b,2.+b*cos(p.y+t*d.y));}
      gelN=unit(cross(ab*scale,ac*scale))*sign(det);
      gelD=unit(d*scale);
    }
 }
 return hit;
}
bool isGel=false;
vec3 gelColor(float path){
 isGel=true;
 float u=vm/4500.;
 vec3 color=vec3(.026,.098,.745);
 color=mix(color,vec3(.02,.63,1.),min(1.,4.*u));
 color=mix(color,vec3(.14,.91,.70),clamp(4.*u-1.,0.,1.));
 color=mix(color,vec3(1.,.88,.12),clamp(4.*u-2.,0.,1.));
 color=mix(color,vec3(1.,.055,.03),clamp(4.*u-3.,0.,1.));
 float illum=.58+.40*max(dot(gelN,unit(vec3(-.43,.86,-.3))),0.)+.20*abs(dot(gelN,gelD));
 return color*illum+.038*pow(1.-abs(dot(gelN,gelD)),3.);
}
bool throat(vec3 q,vec3 v,int ch,float length_,float path){
 float lim=length_;
 return query(ch+1,q*vec3(-1,1,-1)-lead,v*vec3(-1,1,-1),path,lim);
}
vec3 rimCoords(vec3 q){return vec3(-q.x,q.y,atan(sin(q.z),-cos(q.z)));}
bool inBend(vec3 q,vec3 v,vec3 Q,vec3 V,float len,float dist){
 if(roots[4]<0)return false;
 vec3 a=rimCoords(q),b=rimCoords(Q);
 if(abs(a.z)>1.7&&abs(b.z)>1.7)return false;
 vec3 m=len*v*vec3(-1,1,-1),n=len*V*vec3(-1,1,-1);
 vec3 p=a;
 for(int i=1;i<=3;i++){
   float u=float(i)/3.,r=1.-u;
   vec3 x=mix(a,b,u*u*(3.-2.*u))+u*r*(r*m-u*n);
   float limit=1.000001;
   if(query(4,p,x-p,dist,limit))return true;
   p=x;
 }
 return false;
}
