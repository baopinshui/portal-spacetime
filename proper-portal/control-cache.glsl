// Evaluate the original JSON-key quintic. The host stores its endpoints
// beside each trajectory sample; no persistent per-ray coefficient array.
uniform vec3 uProperFixedOmega[16];
PC pgCachedControls(int m,float t){
 PC C;C.a=C.w=C.ad=C.wd=vec3(0.);vec4 info=uProperRanges[m];if(info.y<2.)return C;
 if(uProperConstant[m]!=0){
  if(uProperControlBounds[m].x>0.)C.a=pmTex(int(info.x),16).xyz;
  C.w=uProperFixedOmega[m];return C;
 }
 float cycle,phase=pmPhase(m,t,cycle),u=(phase-info.z)/info.w;
 if(u<0.||u>info.y-1.)return C;
 int j=min(int(floor(u)),int(info.y)-2),row=int(info.x)+j;
 vec4 a=pmTex(row,16),w=pmTex(row,17),second=pmTex(row,18);
 // Harmonic motion shares the table's cubic acceleration and its derivative.
 if(second.w>0.){float x=u-a.w;vec3 third=pmTex(row,19).xyz;C.a=a.xyz+x*(w.xyz+x*(second.xyz+x*third));C.ad=(w.xyz+x*(2.*second.xyz+3.*x*third))/info.w;return C;}
 float x=(u-a.w)*abs(w.w);
 // At most one original key lies inside a table interval (there are at
 // least 32 samples per key interval). Select its exact right polynomial.
 if(x>1.){row++;a=pmTex(row,16);w=pmTex(row,17);x=(u-a.w)*abs(w.w);}
 C.a=a.xyz;C.w=w.xyz;if(w.w<0.)return C;
 vec3 da=pmTex(row,18).xyz,dw=pmTex(row,19).xyz;
 float f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)*w.w/info.w;
 C.a+=f*da;C.w+=f*dw;C.ad=df*da;C.wd=df*dw;return C;
}
