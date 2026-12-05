// Query every visible layer inside ONE accepted transport segment. The ray
// integrator's endpoint and tangent are never replaced by a material hit.
bool materialQueryFailed=false;
float materialSegment(int chart,vec3 origin,vec3 direction,float time,float temporal,float limit,float scale,out vec4 hitK){
 bool curved=matCurve;float length0=matLength,offset=0.;
 vec4 start0=matStart,end0=matEnd,d0=matD0,d1=matD1;
 vec4 A=vec4(0.),B=vec4(0.);
 if(curved){A=3.*(end0-start0)/length0-2.*d0-d1;B=d0+d1-2.*(end0-start0)/length0;}
 materialQueryFailed=false;
 for(int layer=0;layer<uBudget;layer++){
  vec4 point=vec4(time,origin)+offset*vec4(temporal,direction),tangent=vec4(temporal,direction);
  if(curved){float u=offset/length0;point=start0+offset*(d0+u*(A+u*B));tangent=d0+u*(2.*A+3.*u*B);matStart=point;matD0=tangent;matEnd=end0;matD1=d1;matLength=length0-offset;}
  solidRayLimit=limit-offset;
  // Ordinary primitives retain their existing endpoint-chord query. Material
  // primitives use matStart/End/D0/D1 inside the shared scene query instead.
  vec4 queryK=curved?(end0-point)/(length0-offset):tangent;
  float hit=scene4(chart,point.yzw,queryK.yzw,point.x,queryK.x);
  hitK=solidNearest&&curved?matDerivative(hit):queryK;
  if(!solidNearest||solidOpacity>=.9999||hit>=solidRayLimit)return hit<FAR*.5?offset+hit:FAR;
  vec3 color;float energy;esShade(hitK,scale,color,energy);
  if(uRadiometry>0.&&!esDataColor()){
   vec3 unshifted=color;float D=1./max(energy,1.e-8);
   if(uColorShift)color=shiftRGB(color,D);
   if(uDoppler)color*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);
   color=mix(unshifted,color,uRadiometry);
  }
  solidAccum+=solidTransmission*solidOpacity*color;solidTransmission*=1.-solidOpacity;
  offset+=hit+3.e-5;
  if(offset>=limit){solidNearest=false;nearestRow=-1;return FAR;}
 }
 materialQueryFailed=true;return FAR;
}
