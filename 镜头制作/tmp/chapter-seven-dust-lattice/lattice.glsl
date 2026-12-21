uniform vec4 uDust; // grid intervals, retained and new node radii, fraction of the continuum surface
bool dustPainted=false;
float dustIntersect(vec3 p,vec3 d,float limit,out vec3 normal){
  normal=vec3(0.);
  int steps=int(uDust.x+.5);
  float h=.88/float(steps),reach=max(uDust.y,uDust.z);
  if(reach<=0.)return limit;
  vec2 span;vec3 enterN,exitN;
  // At the end this is the exact .88 m cube, rendered with the finite-element material's lighting.
  bool face=bodySlab(p,d,vec3(.44),span,enterN,exitN);
  float tFace=face?span.x:limit;
  vec3 faceN=enterN;
  if(face && tFace<=0.){tFace=span.y;faceN=exitN;}
  float fill=uDust.w;
  if(fill>=1.){normal=faceN;return tFace>0.?min(tFace,limit):limit;}
  if(!bodySlab(p,d,vec3(.44+reach),span,enterN,exitN))return limit;
  float t=max(0.,span.x),end=min(limit,span.y);
  if(t>=end)return limit;
  float candidate=limit;vec3 candidateN=vec3(0.);
  if(fill>0.&&face&&tFace>0.&&tFace<end){
    vec3 pt=(p+d*tFace+vec3(.44))/h;
    vec3 uv=(pt-round(pt))*(vec3(1.)-abs(faceN));
    if(length(uv)<=fill*.708){candidate=tFace;candidateN=faceN;end=min(end,tFace);}
  }
  vec3 start=(p+t*d+vec3(.44))/h;
  ivec3 cell=clamp(ivec3(floor(start+.5)),ivec3(0),ivec3(steps));
  ivec3 stepDir=ivec3(sign(d));
  vec3 inv=vec3(abs(d.x)>1.e-12?1./d.x:0.,abs(d.y)>1.e-12?1./d.y:0.,abs(d.z)>1.e-12?1./d.z:0.);
  vec3 edge=(vec3(cell)+.5*vec3(stepDir))*h-.44;
  vec3 next=mix(vec3(1.e19),(edge-p)*inv,notEqual(stepDir,ivec3(0)));
  vec3 stride=abs(inv)*h;
  float dd=dot(d,d);
  for(int j=0;j<390;j++){
    bool retained=all(equal(cell & ivec3(1),ivec3(0)));
    float r=retained?uDust.y:uDust.z;
    // Shrinking the small outward caps keeps the final surface exactly on the original bounds.
    if(any(equal(cell,ivec3(0)))||any(equal(cell,ivec3(steps))))r*=1.-fill;
    if(r>0.){
      vec3 c=vec3(cell)*h-.44,w=p-c;float tm=-dot(w,d)/dd;
      vec3 perp=w+d*tm;float discr=r*r-dot(perp,perp);
      if(discr>=0.){
        float hit=tm-sqrt(discr/dd);
        if(hit>0.&&hit<end){
          normal=normalize(w+hit*d);
          if(face&&fill>0.)normal=normalize(mix(normal,faceN,fill*.95));
          return hit;
        }
      }
    }
    float boundary=min(next.x,min(next.y,next.z));if(boundary>=end)break;
    bvec3 crossAxis=lessThanEqual(next,vec3(boundary));cell+=ivec3(crossAxis)*stepDir;
    if(any(lessThan(cell,ivec3(0)))||any(greaterThan(cell,ivec3(steps))))break;
    next+=mix(vec3(0.),stride,crossAxis);
  }
  normal=candidateN;return candidate;
}

