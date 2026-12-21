uniform vec2 stressMix; // medium strength and energy-to-pressure interpolation
uniform vec2 section; // height in gate A's local rest frame, visibility
vec3 volumeLight=vec3(0.);
float volumeT=1.;
float unitRamp(float x,float lo,float hi){return clamp((x-lo)/(hi-lo),0.,1.);}
vec3 jetColor(float x){
  return vec3(unitRamp(x,.35,.66)-.5*unitRamp(x,.89,1.),
              unitRamp(x,.125,.375)-unitRamp(x,.64,.91),
              .5+.5*unitRamp(x,0.,.11)-unitRamp(x,.34,.65));
}
void sampleStress(vec3 angles,float ds){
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
  float y=rho*sin(angles.z), offset=y-section.x;
  float swept=smoothstep(-.045,.045,offset);
  float localSection=rayPair==0?section.y:0.;float marking=localSection*exp(-offset*offset/.005);
  color=mix(color*.59,color,1.-localSection*(1.-swept));
  color=mix(color,vec3(1.,.96,.66),marking*.94);
  // Accumulate premultiplied transfer colors. Applying the inverse display
  // response to each sample separately would bleach mixed hues.
  float extinction=(.045+3.8*e*e*e*e+2.1*marking)*stressMix.x/h;
  float trans=exp(-extinction*ds);
  volumeLight+=volumeT*(1.-trans)*color;
  volumeT*=trans;
}
// A finite section plane in the exterior orthonormal frame. Test only the
// already traced segment so foreground objects and gate events occlude it.
void sheetSegment(vec3 q,vec3 v,float limit){
  if(section.y<=0.||v.y==0.)return;
  float t=(section.x-q.y)/v.y;
  if(t<=0.||t>=limit)return;
  vec2 uv=q.xz+t*v.xz;
  vec2 margin=vec2(uParams.x+uParams.y+.32,1.08)-abs(uv);
  float edge=min(margin.x,margin.y);
  if(edge<0.)return;
  float outline=1.-smoothstep(.012,.031,edge);
  vec2 d=abs(fract(uv/.5+.5)-.5)*.5;
  float rules=1.-smoothstep(.004,.014,min(d.x,d.y));
  float alpha=section.y*(.20+.53*outline+.12*rules);
  volumeLight+=volumeT*alpha*mix(vec3(.30,.77,.86),vec3(.77,.99,1.),outline);
  volumeT*=1.-alpha;
}

