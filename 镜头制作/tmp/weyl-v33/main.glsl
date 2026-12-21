  float scale=length(past.yzw),path=0.,err=0.,source=1.;
  vec4 X=vec4(uCamTime,uCamQ),K=past/scale;
  // Keep the observer's length scale separate from Lorentz energy changes.
  // A power of two in S cancels an equal winding exactly in log space.
  int last=0,bank=-1,wind=0,events=0,steps=0,rimSteps=0,status=2;
  vec3 color=vec3(0.);
  bool inRim=uCamChart==3;
  float L=inRim?(uParams.x+(uParams.y-uParams.z*cos(X.y/uParams.z))*cos(X.z))*K.w:crossZ(X.yz,K.yz);
  for(int loop=0;loop<uBudget;loop++){
   steps=loop+1;
   if(!finite3(X.yzw)||!finite1(X.x)||!finite3(K.yzw)||!finite1(K.x)||!finite1(scale)){status=3;break;}
   vec3 q,v;float t,dT;
   if(!inRim){
    int kind=0,m=0;float s=FAR;mouthUnresolvedDistance=FAR;
    for(int j=0;j<2;j++)portalEvent(X,K,j,last,bank,s,kind,m);
    float hit=weylScene(X,K,s);
    if(mouthUnresolvedDistance<min(hit,FAR*.5)){status=4;break;}
    if(nearestRow>=0){
     shadeObjectHit(K,scale,path,hit,color,source);
     X+=hit*K;path+=hit;status=0;break;
    }
    if(kind==0){color=sky(K.yzw);source=emitterFrequency(K,vec4(1.,0.,0.,0.),scale);status=0;break;}
    X+=s*K;path+=s;events++;
    if(kind<=2){
     last=kind;bank=1-m;
     X=m==0?worldX(X,1):localX(X,1);
     K=zBoost(K,m==0?uBeta:-uBeta);
     float gain=length(K.yzw);K/=gain;scale*=gain;L*=(m==0?.5:2.)/gain;
     if(kind==1)orientWall(X,K,L);
     wind+=m==0?1:-1;
     path*=m==0?.5:2.;
     if(uRayMix==0.)K.x=-1.;
     int tail=emptyTail(X,K,m,kind,uBudget-steps,L);
     if(tail!=0){status=tail;break;}
     continue;
    }
    float gain;rimEntry(X,K,m,kind,q,v,t,dT,gain);
    scale*=gain;wind-=m;
    L*=(m==0?1.:2.)/gain;
    float rp=uParams.x+(uParams.y-uParams.z*cos(q.x/uParams.z))*cos(q.y);
    v.z=L/rp;
    if(m==1)path*=2.;
   }else{q=X.yzw;v=K.yzw;t=X.x;dT=K.x;inRim=false;}
   vec3 Q,V;float dist;int count;
   pgStaticTransit(q,v,dT,uBudget-loop,Q,V,dist,count);
   loop+=count-1;steps=loop+1;rimSteps+=count;
   if(!finite3(Q)||!finite3(V)){status=3;break;}
   if(abs(Q.x)<HALFPI*uParams.z && abs(Q.y)<HALFPI)break;
   // Convert the exact dimensionless boundary back to s = ±a.
   if(abs(Q.x)>=HALFPI*uParams.z)Q.x=sign(Q.x)*uParams.y;
   err=max(err,abs(dot(V,V)-1.));
   rimExit(Q,normalize(V),t+dist*dT,dT,X,K,bank,last);
   path=(path+dist)*(bank==0?1.:.5);
   float gain=length(K.yzw);K/=gain;scale*=gain;L*=(bank==0?1.:.5)/gain;orientWall(X,K,L);
   if(uRayMix==0.)K.x=-1.;
   wind+=bank;events++;
  }
  if(uDebug==5){outColor=vec4(float(status)/255.,min(float(steps),255.)/255.,min(float(events),255.)/255.,1.);return;}
  if(uDebug==6){outColor=X;return;}
  if(uDebug==7){outColor=K*(scale*exp2(float(wind)-uLogRuler));return;}
  if(uDebug==8){outColor=vec4(float(wind),float(events),err,float(status));return;}
  if(uDebug==1)color=vec3(float(rimSteps)/float(uBudget),float(events)/10.,status==2?.85:.12);
  if(uDebug==2){float e=clamp((log(max(err,1.e-9))/log(10.)+8.)/6.,0.,1.);color=vec3(e,.45*(1.-e),1.-e);}
  if(uDebug==3)color=.5+.5*K.yzw;
  if(uDebug==4)color=wind==0?vec3(.075,.1,.14):mix(vec3(.08,.11,.16),wind>0?vec3(.12,.8,.98):vec3(1.,.42,.09),1.-exp(-.62*abs(float(wind))));
  if(uDebug!=0&&status==1)color=vec3(.035,.03,.12);
  if(uDebug!=0&&status==2)color=vec3(.65,.02,.4);
  if(status==3||!finite3(color)){outColor=vec4(1.,0.,1.,1.);return;}
  if(status==4){outColor=vec4(1.,.75,.04,1.);return;}
  if(uDebug==0){
   if(status==0&&uRadiometry>0.&&(uColorShift||uDoppler)){
    vec3 raw=color;
    float logD=(uLogRuler-float(wind))-log2(source);
    if(uColorShift){
     // Exact constant tails of the v3.3 palette. Below 440/750 all bands
     // are red. Above 645/453 all three use their blue endpoint wavelengths.
     float paletteD=exp2(clamp(logD,log2(440./750.),log2(645./453.)));
     color=shiftRGB(color,paletteD);
    }
    if(uDoppler){
     // Bound only the display multiplier, including a user maximum of zero.
     float top=log2(max(1.,uBrightnessRange.y));
     color*=clamp(exp2(min(3.*logD,top)),uBrightnessRange.x,uBrightnessRange.y);
    }
    color=mix(raw,color,uRadiometry);
   }
   color=1.-exp(-max(color,vec3(0.))*uExposure);
  }
  color=pow(clamp(color,0.,1.),vec3(1./2.2));
  outColor=vec4(uDebug==0?displayCurve(color):color,1.);
}
