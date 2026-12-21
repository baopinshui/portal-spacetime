// Ordinary-side continuation. The observer is in the symmetry plane
// between A (z = 0) and B (z = -2.8 m). Only the transverse offset changes.
uniform vec2 gaze;  // cos(yaw), sin(yaw); yaw 0 looks along -x
uniform bool splitView;
const float interval=2.8;
const float lag=10.+8.*(1./g-1.);
bool fault=false;

// r is the transverse position on the first plane, h is the displacement
// per full gap. Solve |r+n*h| = R using the positive root. All previous
// chords have both endpoints inside the aperture; no scene object lies
// inside that cylinder. No loop count is imposed on the stationary images.
float interiorCount(vec2 r,vec2 h) {
  float d=4.-dot(r,r);
  if(d<=0.)return 0.;
  float a=dot(h,h),b=dot(r,h);
  float s=sqrt(b*b+a*d);
  return ceil(b>=0.?d/(s+b):(s-b)/a);
}

vec3 traceAxis(vec3 dir){
  const float halfGap=interval*.5;
  vec3 start=vec3(carrier,0.,-halfGap);
  bool b=dir.z<0.;
  float az=abs(dir.z);
  if(az<1.e-9)return show(shadeWorld(start,dir,0.),1.);
  float stepD=interval/az;
  vec2 h=dir.xy*stepD;
  vec2 r0=start.xy+h*.5;
  float first=-p-.5*stepD/c;
  vec3 mark;
  if(dot(r0,r0)>=4.){
    if(marker(r0,b,dir.z,mark))return show(mark,1.);
    return show(shadeWorld(start,dir,0.),1.);
  }
  // The axial ray has no source on this branch. The same limit also
  // covers a ray with subnormal transverse momentum.
  if(dot(h,h)==0.)return vec3(0.);
  float through=interiorCount(r0,h);
  // The event on A at clock time t maps to t-lag on B. At B the
  // backward ray maps to t+lag on A. For the latter branch every
  // remaining crossing is therefore in the final static epoch.
  float staticCount=b?through:max(0.,1.+floor((first-15.-lag)/(lag+stepD/c)));
  float count=min(staticCount,through);
  float len=0.,t=-p;
  if(count>0.){
    start=vec3(r0+(count-1.)*h,b?0.:-interval);
    len=(count-.5)*stepD;
    t+=(b?lag:-lag)*count-len/c;
  }
  if(count==through){
    vec2 miss=r0+count*h;
    if(marker(miss,b,dir.z,mark))return show(mark,1.);
    return show(shadeWorld(start,dir,len),1.);
  }

  // A -> B reaches the earlier changing-scale history. After at most
  // one crossing here, each remaining passage reduces D by exactly 3.
  // Four such passages take even D=1 past the pure black boundary.
  float D=1.;
  for(int i=0;i<5;i++){
    float dist=-start.z/dir.z;
    vec2 hit=start.xy+dist*dir.xy;
    if(marker(hit,false,dir.z,mark))return show(mark,D);
    if(dot(hit,hit)>=4.)return show(shadeWorld(start,dir,len),D);
    t=toB(t-dist/c);
    float k=bScale(t);
    len+=dist;D*=k;
    if(D<=1./64.)return vec3(0.);
    start=vec3(k*hit,-gap(t));
  }
  fault=true;
  return vec3(0.);
}
vec3 direction(vec2 f,vec2 basis){
  return normalize(vec3(-basis.x-f.x*basis.y,f.y,basis.y-f.x*basis.x));
}
void main(){
  vec2 uv=gl_FragCoord.xy,extent=screenSize,basis=gaze;
  if(splitView){
    extent.x*=.5;
    bool right=uv.x>=extent.x;
    if(right)uv.x-=extent.x;
    basis=vec2(0.,right?-1.:1.);
  }
  float pixel=2.*tanF/extent.x;
  vec2 f=(uv-.5*extent)*pixel;
  vec3 d=direction(f,basis);
  // The projected spacing between the nested circles decreases as 1/n².
  // Supersample only where rings approach a pixel in the viewing plane.
  float st=dot(d.xy,d.xy);
  vec3 rgb=vec3(0.);
  if(st<.04){
    int m=st<.0036?4:2;
    for(int i=0;i<m*m;i++){
      vec2 delta=(vec2(i%m,i/m)+.5)/float(m)-.5;
      rgb+=traceAxis(direction(f+pixel*delta,basis));
    }
    rgb/=float(m*m);
  }else rgb=traceAxis(d);
  bool bad=fault||any(isnan(rgb))||any(isinf(rgb));
  outColor=diagnostics?vec4(float(bad),0.,0.,1.):vec4(rgb,1.);
}
