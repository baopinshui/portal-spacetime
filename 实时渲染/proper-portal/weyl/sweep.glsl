// The union of active and asymptotic trajectory intervals bounds the
// moving disk. The active table is padded by the largest radius.
void waveTail(int m,PM P,vec4 X,vec4 K,float signT,float limit,inout float lo,inout float hi){
 vec4 a=pmInverse(P,X-P.z),b=pmInverse(P,K);
 float r=mouthDim.x+mouthDim.y,l=0.,h=limit;
 if(!boxInterval(a.yzw,b.yzw,vec3(r),l,h))return;
 if(signT!=0.){
  if(signT*b.x>0.)l=max(l,-a.x/b.x);
  else if(signT*b.x<0.)h=min(h,-a.x/b.x);
  else if(signT*a.x<0.)return;
 }
 if(h>=l){lo=min(lo,l);hi=max(hi,h);}
}
float waveHit(int m,vec4 X,vec4 K,float cutoff){
 vec4 range=uProperRanges[m],sp=uPulse[m];
 float lo=FAR,hi=-FAR,l,h;
 if(range.y<2.)waveTail(m,pmAt(m,0.),X,K,0.,cutoff,lo,hi);
 else{
  if(pmMouthTube(m,X,K,cutoff,l,h)){lo=l;hi=h;}
  if(uProperMeta[m].x<.5)for(int j=0;j<2;j++)waveTail(m,pmAt(m,range.z+float(j)*(range.y-1.)*range.w),X,K,j==0?-1.:1.,cutoff,lo,hi);
 }
 l=max(lo,0.);hi=min(cutoff,hi);if(l>hi)return FAR;
 float seed=0.,speed=(uParams.x+uParams.y)*uScaleMap[m].x*sp.x*sp.y;
 for(int j=0;j<uProperLimits.y;j++){
  if(l>hi)break;
  PM P;vec4 event=pmLocateSeed(m,X+l*K,P,seed,j>0&&range.y>=2.&&uProperMeta[m].y<.5);
  vec4 v=pmCoordinateK(P,event.yzw,K);
  vec2 sc=atLocal(m,event.x);mouthDim=uParams*sc.x;
  float d=diskF(event.yzw);vec3 n=diskN(event.yzw);
  float slope=dot(n,v.yzw)-(uParams.x*length(n.xy)+uParams.y)*sc.y*v.x;
  if(abs(d)<max(mouthEps(),2.e-5*sc.x)&&slope<0.){
   pmHitMouth=m;pmHitFrame=P;pmHitEvent=event;pmHitK=pmInverse(P,K);return l;
  }
  float lim=min(hi-l+2.e-6,.5/length(K));
  float ds=min(lim,abs(d)/max(2.*(length(v.yzw)+speed*abs(v.x)),1.e-10));
  // The moving support-plane contribution adds |lambda''| and
  // |lambda'| times the second derivative of proper time.
  ds=max(ds,pmSupportSpan(m,P,event.yzw,K,v,d,slope,lim,speed));
  ds=max(ds,2.e-6*sc.x);
  l+=ds;seed=event.x+v.x*ds;
  if(j==uProperLimits.y-1)mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);
 }
 return FAR;
}
