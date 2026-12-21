uniform vec2 stressMix; // medium strength and energy-to-pressure interpolation
vec3 volumeLight=vec3(0.);
float volumeT=1.;
float unitRamp(float x,float lo,float hi){return clamp((x-lo)/(hi-lo),0.,1.);}
vec3 jetColor(float x){
  return vec3(unitRamp(x,.35,.66)-.5*unitRamp(x,.89,1.),
              unitRamp(x,.125,.375)-unitRamp(x,.64,.91),
              .5+.5*unitRamp(x,0.,.11)-unitRamp(x,.34,.65));
}
void sampleStress(vec2 angles,float ds){
  float R=uParams.x,a=uParams.y,h=uParams.z;
  float ct=cos(angles.x), cb=cos(angles.y);
  float b=a-h*ct,rho=R+b*cb;
  vec3 k=vec3(1./h,-ct/b,-ct*cb/rho);
  vec3 products=k.yzx*k.zxy;
  // For the displayed default regular gate (a>2h), all four extrema are at theta=beta=0.
  vec3 atPeak=vec3(1./h,-1./(a-h),-1./(R+a-h));
  vec3 peaks=atPeak.yzx*atPeak.zxy;
  float e=clamp(dot(products,vec3(1.))/dot(peaks,vec3(1.)),0.,1.);
  vec3 pressures=clamp(products/peaks,0.,1.);
  vec3 color=mix(jetColor(e),pressures,stressMix.y);
  // Accumulate premultiplied transfer colors. Applying the inverse display
  // response to each sample separately would bleach mixed hues.
  float extinction=(.045+3.8*e*e*e*e)*stressMix.x/h;
  float trans=exp(-extinction*ds);
  volumeLight+=volumeT*(1.-trans)*color;
  volumeT*=trans;
}
