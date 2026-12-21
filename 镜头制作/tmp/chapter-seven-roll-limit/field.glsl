uniform vec4 filmState; // FEM visibility, field visibility, probe's A-side z, crossing epoch
float fieldTrans=1.;
vec3 fieldLight=vec3(0.);
bool probeHit=false;
vec3 probeColor;

// Third chapter's absorb-and-emit transfer, evaluated on the same geodesic step.
void sampleLayer(int chart,vec3 q,float distance){
 float h=uParams.z,a=uParams.y,R=uParams.x;
 float u=chart==3?q.x/a:q.z/a, ratio;
 if(chart==3){
  float co=cos(q.x/h),b=a-h*co;
  ratio=abs(co)/(h*b)*(.3*2./PI)*(.3-.3*2./PI);
 }else{
  float t=1.-u*u;
  ratio=dot(q.xy,q.xy)/(R*R)*pow(.3/a,2.)*t*t*t*t;
 }
 float z=clamp(log(1.+120.*ratio)/log(120001.),0.,1.);
 vec3 color=clamp(1.5-abs(4.*z-vec3(3.,2.,1.)),0.,1.);
 float T=exp(-filmState.y*distance/h*(.16+1.45*z*z));
 fieldLight+=fieldTrans*(1.-T)*color;fieldTrans*=T;
}

mat2 filmRot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}

// In the zero-thickness limit conserve tangential p and p_tau on the disk.
// Work in paired tangent axes. The normal momentum follows from the null shell.
void thinRoll(int m,inout vec3 q,inout vec3 v,inout float kt,float t,inout float scale){
 int other=1-m;
 PM p=pmAt(m,t),b=pmAt(other,t);
 vec3 loc=glueFour(m,pmInverse(p,vec4(t,q)-p.z),true).yzw;
 vec4 k=glueFour(m,pmInverse(p,vec4(kt,v)),true);
 float dOmega=(m==0?-1.:1.)*uElasticOrbit.w*uInvC;
 float tout=k.x+dOmega*(loc.x*k.z-loc.y*k.y);
 float nz=tout*tout-dot(k.yz,k.yz);
 if(nz<0.){v.z=-v.z;return;}
 vec3 disp=glueFour(other,vec4(0.,loc.xy,0.),false).yzw;
 vec4 ray=b.F*glueFour(other,vec4(tout,k.yz,-sign(k.w)*sqrt(nz)),false);
 q=b.z.yzw+(b.F*vec4(0.,disp)).yzw;
 float l=length(ray.yzw);v=ray.yzw/l;kt=ray.x/l;scale*=l;
}

// Two clipped copies of one small checker marker, seen by direct and traversing rays.
// The B copy stays inertial after emerging, with the tetrad at its crossing event.
void marker(vec3 ro,vec3 rd,float dt,inout float best){
 float z0=filmState.z,angle=filmState.w*uElasticOrbit.w;
 vec3 halfsize=vec3(.145);
 for(int m=0;m<2;m++){
  vec3 p=ro-vec3(m==0?-3.:3.,0.,0.),d=rd;
  if(m==1){p.xy=filmRot(-angle)*p.xy;p.x=-p.x;p.z=-p.z;
           d.xy=filmRot(-angle)*d.xy;d.x=-d.x;d.z=-d.z;}
  p-=vec3(.8,0.,z0);d.z+=1.44*dt*uInvC;
  vec2 roots;vec3 n0,n1;
  if(!bodySlab(p,d,halfsize,roots,n0,n1))continue;
  for(int j=0;j<2;j++){
   float t=roots[j];if(t<=2.e-5||t>=best||ro.z+rd.z*t<0.)continue;
   vec3 n=j==0?n0:n1,hit=p+d*t;
   vec3 base=boxChecker(hit,n,halfsize,vec3(.20,.58,.94),max(.0002,t*uTanHalfFov/uResolution.x));
   probeColor=shadeLit(base,n,unit(d),t,.65,unit(vec3(-.45,.9,.35)));
   if(uParams.y==0.&&abs(z0)<.15){
    float cut=1.-smoothstep(.002,.013,ro.z+rd.z*t);
    probeColor=mix(probeColor,vec3(1.9,1.35,.48),cut*.8);
   }
   probeHit=true;solidNearest=false;nearestRow=0;best=t;
  }
 }
}
