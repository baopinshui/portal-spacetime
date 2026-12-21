uniform int uProperPlanar[16];uniform vec4 uProperMouthLower[16],uProperMouthUpper[16];int ptContact=-1;
bool pmBox(vec4 X,vec4 K,vec4 low,vec4 high,float cutoff,out float lo,out float hi){lo=0.;hi=cutoff;for(int j=0;j<4;j++){if(abs(K[j])<1.e-12){if(X[j]<low[j]||X[j]>high[j])return false;}else{float a=(low[j]-X[j])/K[j],b=(high[j]-X[j])/K[j];lo=max(lo,min(a,b));hi=min(hi,max(a,b));}}return hi>=lo;}
bool pmTube(int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){if(uProperMeta[m].x>.5){vec3 v=uProperCycle[m].yzw/uProperCycle[m].x;X.yzw-=v*X.x;K.yzw-=v*K.x;}return pmBox(X,K,uProperLower[m],uProperUpper[m],cutoff,lo,hi);}
bool pmMouthTube(int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){if(uProperMeta[m].x>.5){vec3 v=uProperCycle[m].yzw/uProperCycle[m].x;X.yzw-=v*X.x;K.yzw-=v*K.x;}return pmBox(X,K,uProperMouthLower[m],uProperMouthUpper[m],cutoff,lo,hi);}
float pmHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){if(pmHitMouth==m)pmHitMouth=-1;if(ptContact==m&&uProperPlanar[m]!=0)return FAR;if(uProperRanges[m].y<2.){if(uParams.y==0.){vec3 p=mouthLocalEvent(m,vec4(t,x)).yzw,k=mouthLocalFour(m,vec4(kt,v)).yzw;float d=FAR;if(k.z!=0.)d=-p.z/k.z;else if(abs(p.z)<1.e-7){float a=dot(k.xy,k.xy),b=dot(p.xy,k.xy),c=dot(p.xy,p.xy)-uParams.x*uParams.x,D=b*b-a*c;if(a>0.&&b<0.&&c>0.&&D>=0.)d=c/(-b+sqrt(D));}return d>2.e-5&&d<cutoff&&length((p+d*k).xy)<=uParams.x+2.e-6?d:FAR;}return mouthHit(x,v,t,kt,m,cutoff);}vec4 X=vec4(t,x),K=vec4(kt,v),info=uProperRanges[m];float best=cutoff;
 // Every orientation fits inside the rest-frame enclosing sphere. Reject
 // empty ray lanes before fetching/interpolating any moving tetrad.
 if(uProperMeta[m].y>.5){vec3 p=mouthLocalEvent(m,X).yzw,v=mouthLocalFour(m,K).yzw;float vv=dot(v,v),closest=vv>0.?clamp(-dot(p,v)/vv,0.,cutoff):0.,r=uParams.x+uParams.y+2.e-5;if(dot(p+closest*v,p+closest*v)>r*r)return FAR;}
 // Rotation about the circular mouth's own normal preserves its boundary
 // for any angular history. Only the event frame needs its actual rotation.
 if(uProperMeta[m].y>.5&&uProperPlanar[m]!=0)return pmSteadyHit(mouthLocalEvent(m,X).yzw,mouthLocalFour(m,K),vec3(0.),cutoff);
 // A constant interval inside an arbitrary JSON motion admits the same exact
 // rigid solver as an eternal spin. Certify the entire enclosing-sphere
 // segment against the original key interval before using it.
 float rigidLo=0.,rigidHi=cutoff;bool rigid=uProperSteady[m]!=0;
 if(!rigid&&uProperMeta[m].y>.5){
  vec4 e=mouthLocalEvent(m,X),k=mouthLocalFour(m,K);float aa=dot(k.yzw,k.yzw),bb=dot(e.yzw,k.yzw),radius=uParams.x+uParams.y,cc=dot(e.yzw,e.yzw)-radius*radius;
  float D=bb*bb-aa*cc;
  if(aa>0.&&D>=0.){float root=sqrt(D);rigidLo=max(0.,(-bb-root)/aa);rigidHi=min(cutoff,(-bb+root)/aa);float begin,end,first=e.x+k.x*rigidLo,last=e.x+k.x*rigidHi;
   rigid=rigidHi>=rigidLo&&pmConstantSpan(m,.5*(first+last),begin,end)&&min(first,last)>=begin&&max(first,last)<=end;
  }
 }
 if(rigid){PM frame;vec4 event=pmLocate(m,X+rigidLo*K,frame);vec4 rest=pmInverse(frame,K);float span=rigidHi-rigidLo,previousUnresolved=mouthUnresolvedDistance;mouthUnresolvedDistance=FAR;float h=pmSteadyHit(event.yzw,rest,frame.w,span);mouthUnresolvedDistance=min(previousUnresolved,rigidLo+mouthUnresolvedDistance);
#ifndef THIN_PROGRAM
if(h<span){float w=length(frame.w),angle=w*rest.x*h;vec3 axis=w>0.?frame.w/w:vec3(0.,0.,1.);pmHitMouth=m;pmHitFrame=frame;pmHitFrame.z+=frame.F[0]*(rest.x*h);for(int j=0;j<3;j++){vec3 unit=vec3(0.);unit[j]=1.;pmHitFrame.F[j+1]=frame.F*vec4(0.,pmRotate(unit,axis,angle));}vec3 q=pmRotate(event.yzw+h*rest.yzw,axis,-angle);float rho=length(q.xy),dr=max(0.,rho-uParams.x),d=length(vec2(dr,q.z));if(d>0.){q.xy*=rho>0.?(min(rho,uParams.x)+dr*uParams.y/d)/rho:1.;q.z*=uParams.y/d;}pmHitEvent=vec4(event.x+rest.x*h,q);pmHitK=vec4(rest.x,pmRotate(rest.yzw,axis,-angle));}
#endif
return h<span?rigidLo+h:FAR;}
 if(uProperMeta[m].x<.5)for(int side=0;side<uProperPasses;side++){float tau=info.z+float(side)*(info.y-1.)*info.w;PM P=pmAt(m,tau);vec4 p=pmInverse(P,X-P.z),k=pmInverse(P,K);float previousUnresolved=mouthUnresolvedDistance;float h=mouthHitLocal(p.yzw,k.yzw,best);float uncertainTime=tau+p.x+mouthUnresolvedDistance*k.x;if(mouthUnresolvedDistance<previousUnresolved&&((side==0&&uncertainTime>tau)||(side==1&&uncertainTime<tau)))mouthUnresolvedDistance=previousUnresolved;float eventTau=tau+p.x+h*k.x;if(h<best&&(uParams.y>0.||h>2.e-5)&&((side==0&&eventTau<=tau+1.e-5)||(side==1&&eventTau>=tau-1.e-5)))best=h;}
 float lo,hi;if(!pmMouthTube(m,X,K,best,lo,hi))return best<cutoff?best:FAR;float l=lo,tauSeed=0.,previousL=lo,previousZ=0.;
 float sweepSpeed=0.;
 if(uProperMeta[m].y>.5){vec4 rest=mouthLocalFour(m,K);sweepSpeed=length(rest.yzw)+abs(rest.x)*uParams.x*uProperControlBounds[m].y;}
 for(int j=0;j<uProperLimits.y;j++){if(l>hi)break;PM P;vec4 event=pmLocateSeed(m,X+l*K,P,tauSeed,j>0&&uProperMeta[m].y<.5);vec4 localK=pmCoordinateK(P,event.yzw,K);float d=diskF(event.yzw);bool inMotion=uProperMeta[m].x>.5||(event.x>=info.z-1.e-4&&event.x<=info.z+(info.y-1.)*info.w+1.e-4);
  if(uParams.y==0.){
   // abs(z) has no interior. A representable step can land exactly on the
   // sheet or cross it in one go, especially at large laboratory times.
   bool bracket=j>0&&previousZ*event.w<0.;
   float rho=length(event.yz);
   bool transverse=localK.w!=0.&&event.w*localK.w<=0.;
   bool rim=abs(rho-uParams.x)<2.e-6&&dot(event.yz,localK.yz)<0.;
   if(inMotion&&(bracket||abs(event.w)<2.e-5&&(transverse||rim))){
    float hit=bracket?mix(previousL,l,previousZ/(previousZ-event.w)):l;
    vec2 xy=event.yz+(hit-l)*localK.yz;
    if(hit>2.e-5&&hit<best&&length(xy)<=uParams.x+2.e-6){
     pmHitMouth=m;pmHitFrame=P;pmHitEvent=vec4(event.x+(hit-l)*localK.x,xy,0.);pmHitK=pmInverse(P,K);
     return hit;
    }
   }
   previousL=l;previousZ=event.w;
  }else if(inMotion&&abs(d)<max(epsGeo(),2.e-5)&&dot(diskN(event.yzw),localK.yzw)<-1.e-6){if(l<best){pmHitMouth=m;pmHitFrame=P;pmHitEvent=event;pmHitK=vec4(localK.x*(1.+dot(P.a,event.yzw)),localK.yzw+cross(P.w,event.yzw)*localK.x);}return min(best,l);}
  float limit=min(hi-l+2.e-6,.5/max(length(K),1.e-5)),step=max(2.e-6,min(limit,abs(d)/max(sweepSpeed,max(2.*length(localK.yzw),1.e-6))));step=max(step,pmSupportStep(m,P,event,K,localK,limit));if(uProperSteady[m]!=0)step=max(step,ptPlaneStep(P,event,K,localK,limit));l+=step;tauSeed=event.x+localK.x*step;
  if(j==uProperLimits.y-1)mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);
 }return best<cutoff?best:FAR;
}
