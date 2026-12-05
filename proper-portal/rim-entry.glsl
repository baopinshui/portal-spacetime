// Test the exterior torus in ray coordinates relative to the clipped slab.
// The large camera-to-slab distance must not round away the Newton correction.
float rimEntryOffset(vec4 roots,vec2 seeds,float scale,float closestOffset,float seedOffset,
                     vec3 pLo,vec3 d,float interval,float ep,float residualScale){
  float R=uParams.x,B=uParams.y,span=max(interval,ep);
  for(int j=0;j<6;j++){
    float offset=j<4?closestOffset+scale*roots[min(j,3)]:seedOffset+seeds[clamp(j-4,0,1)];
    if(!finite1(offset)||abs(offset)>.5*FAR)continue;
    if(offset<-.02*span-ep||offset>interval+.02*span+ep)continue;
    for(int polish=0;polish<2;polish++){
      vec3 q=pLo+offset*d;float rh=length(q.xy),dr=rh-R;
      float f=dr*dr+q.z*q.z-B*B;
      float df=2.*(dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z);
      if(abs(df)>1.e-12*scale){float correction=f/df;if(abs(correction)<=.25*span)offset-=correction;}
    }
    if(offset< -ep||offset>interval+ep)continue;
    vec3 q=pLo+offset*d;float rh=length(q.xy),dr=rh-R;
    float f=dr*dr+q.z*q.z-B*B;
    float tolerance=max(residualScale*ep*max(B,abs(dr)),2.e-6*B*B);
    if(rh<R-ep||abs(f)>tolerance)continue;
    float entering=dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z;
    // A convex rounded disk has at most one strictly entering intersection.
    if(entering< -1.e-9*B)return offset;
  }
  return FAR;
}
