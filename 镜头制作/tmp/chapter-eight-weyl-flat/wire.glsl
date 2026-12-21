uniform vec3 study;
const vec3 U=vec3(-.923879533,.382683432,0.);
const vec3 V=vec3(-.382683432,-.923879533,0.);
const vec3 W=vec3(0.,0.,1.);
const float tableZ=1.50722;
const mat3 deskBasis=mat3(U,V,W);
const float span=(1.55/1.27);
struct Gate {vec3 p;mat3 b;float r;};
Gate mouth(bool left){
 float a=left?-.545:.105, r=left?.316:.215;
 return Gate(deskAnchor+deskBasis*vec3(left?-.553:.635,.086,.008+span*r+.04),
             deskBasis*mat3(cos(a),sin(a),0.,-sin(a),cos(a),0.,0.,0.,1.),r);
}
// A line parallel to one coordinate axis. Filter by projected orthogonal pixel distance.
float lattice(vec3 e,vec3 d,float hi,float px,float bias,bool mapped){
 float opacity=0.;
 for(int j=0;j<3;j++){
   if(abs(d.z)>1.e-6){
    vec2 normD=vec2(length(d.xz),length(d.yz));
    for(int i=0;i<5;i++){
     float t=((float(i)*.5-1.)*span-e.z)/d.z;
     if(t<=0.||t>=hi)continue;
     vec2 q=e.xy+t*d.xy;
     if(max(abs(q.x),abs(q.y))>span+.022)continue;
     // Each edge is sampled from the more face-on of its two adjacent planes.
     vec2 dist=abs(q+span-round((q+span)/(span*.5))*(span*.5))*abs(d.z)/normD;
     vec2 sep=dist/((t+bias)*px);
     float dep=1.-smoothstep(-1.2,1.2,dot(e+t*d,d));
     float r=1.55+.35*dep+.80*study.y;
     vec2 cov=1.-smoothstep(vec2(r-.8),vec2(r+.8),sep);
     if(abs(d.x)>abs(d.z))cov.x=0.;
     if(abs(d.y)>abs(d.z))cov.y=0.;
     if(mapped){
        if(j==2&&i==2)continue;
        if(j==0&&abs(q.y)<.25)cov.y=0.;
        if(j==1&&abs(q.x)<.25)cov.x=0.;
     }
     float value=max(cov.x,cov.y);
     opacity=max(opacity,value*(.72+.18*dep+.08*study.y));
    }
   }
   e=e.yzx;d=d.yzx;
 }
 return opacity;
}
float gridRay(Gate g,vec3 e,vec3 d,float t,float px,float bias){
 vec3 x=(e-g.p)*g.b;
 
 if(length(cross(x,d*g.b))>2.11*g.r)return 0.;
 return lattice(x/g.r,d*g.b,t/g.r,px,bias/g.r,bias>0.);
}
float shadowAt(Gate g,vec3 p){
 vec3 x=(p-g.p)*g.b/g.r;
 vec3 d=normalize(deskBasis*vec3(-.22,.25,1.))*g.b;
 float a=lattice(x,d,5.,.002,.8,false);
 float r=length(x.xz-d.xz*(x.y/d.y));
 return (1.-a*.115)*(1.-.24*(1.-smoothstep(.002,.041,abs(r-1.)))*step(x.y,0.));
}
