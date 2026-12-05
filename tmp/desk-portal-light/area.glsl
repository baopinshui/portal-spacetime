void areaLight(vec3 n,vec3 v,float gloss,out float key,out float shine){
  key=0.;shine=0.;
  vec3 vis=vec3(shadow(n,0),shadow(n,1),shadow(n,2));
  bool activeGate=aperture>.003*roomScale;
  int samples=activeGate?36:12;
  float weight=12./float(samples);
  vec3 o=world+n*(.00012*roomScale);
  for(int j=0;j<samples;j++){
    float f=(float(j)+.5)/float(samples);
    vec3 L=mix(barA,barB,f)-o;
    float dist=length(L);vec3 l=L/dist;
    float visibility=mix(vis.x,vis.y,smoothstep(.1127,.50,f))+(vis.z-vis.y)*smoothstep(.5,.8873,f);
    if(activeGate&&(min(hitMouth(o,l,0),hitMouth(o,l,1))<dist||cubeBlocked(o,l,dist)||rimBlock(o,l,dist)))continue;
    barSample(n,v,gloss,l,l,dist,visibility*weight,key,shine);
  }
  if(!activeGate)return;
  for(int entry=0;entry<2;entry++){
    vec3 a=barA,b=barB;
    for(int order=1;order<=3;order++){
      a=across(a,1-entry);b=across(b,1-entry);
      if(!barCanCross(o,a,b,entry))continue;
      for(int j=0;j<samples;j++){
        vec3 target=mix(a,b,(float(j)+.5)/float(samples)),L=target-o;
        float dist=length(L);vec3 l=L/dist;
        if(dot(n,l)<=0.)continue;
        vec3 last=rot(l,entry);
        if(order>=2)last=rot(last,entry);if(order==3)last=rot(last,entry);
        if(dot(-last,aim)<=0.)continue;
        if(imagePath(o,l,dist,entry,order))
          barSample(n,v,gloss,l,last,dist,weight,key,shine);
      }
    }
  }
}
