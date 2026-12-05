const float filmClock=55.;
vec3 rampJet(float x,float d){
  if(x<=0.)return vec3(0);if(x>=d)return vec3(x-.5*d,1,0);
  float u=x/d;
  return vec3(d*u*u*u*(1.-.5*u),u*u*(3.-2.*u),6.*u*(1.-u)/d);
}
vec3 anglesAt(float time,int side){
  float t=time/filmClock;vec3 m=rampJet(t-.45,1.75);
  if(side==0)m-=rampJet(t-14.75,1.60);
  return .90*m*vec3(1.,1./filmClock,1./(filmClock*filmClock));
}
vec3 movement(float time){
  return .90*rampJet(time/filmClock-14.75,1.60)*vec3(1.,1./filmClock,1./(filmClock*filmClock));
}
