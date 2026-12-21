// Tidal sectional curvature |R_{0s0s}| in inverse square metres.
// PG uses the signed transverse distance in units of h; a=h*pi/2.
void sampleSection(int chart,float z0,float z1,float v0,float v1,float lengthPhysical){
  const float inv0=2.45/25.,inv1=1./(25./2.45+8.);
  for(int i=0;i<8;++i){
    float p=(float(i)+.5)/8.;
    float x=mix(z0,z1,p*p*(3.-2.*p))+p*(1.-p)*((1.-p)*v0-p*v1);
    x/=1.570796327;
    float w=.5+x*(15.+x*x*(-10.+3.*x*x))/16.;
    float N=1.-(chart==1?1.:-1.)*uParams.y*x*mix(inv0,inv1,w);
    float shape=abs((1.-x*x)*(1.-3.*x*x))/N;
    float dl=lengthPhysical/8./N;
    sectionIntegral+=dl*vec3(shape,0.,1.);
  }
}
