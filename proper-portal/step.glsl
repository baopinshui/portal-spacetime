    }else if(uProperPairs[rayPair]!=0){
      PG M=pgMetric(rayPair,chart,vec4(rayTime,q));vec4 k0=vec4(rayDT,v),kc=pgCoord(M,k0),z=vec4(rayTime,q);int si=chart==3?0:2;
      if(abs(q[si])>=L-2.e-5*uParams.z&&q[si]*kc[si+1]>0.){q[si]=sign(q[si])*L;throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q[si]>0.?1:0);events++;continue;}
      if(chart==3&&abs(q.y)>=HALFPI-2.e-6&&q.y*kc.z>0.){rimToFace(chart,q,v,sign(q.y));events++;continue;}
      if(chart!=3&&length(q.xy)>=uParams.x-2.e-6&&dot(q.xy,kc.yz)>0.){faceToRim(chart,q,v);events++;continue;}
      float quality=sqrt(uStep/.1),dt=min(.055*quality/max(length(k0),1.e-6),.065*quality*uParams.z/max(abs(kc[si+1]),1.e-7));
      if(chart==3)dt=min(dt,.06*quality/max(max(abs(kc.z),abs(kc.w)),1.e-6));
      dt=min(dt,pmTimeStep(rayPair,rayTime,kc.x));
      vec4 Z=z,K=kc;vec4 pc=pgMomentum(M,kc),momentum;PG end=M;bool stationary=uParams.z<.01*uParams.x&&uProperConstant[2*rayPair]!=0&&uProperConstant[2*rayPair+1]!=0;
      if(stationary){if(!pgHasEnergy){pgConservedEnergy=(-M.N*k0.x+dot(M.beta*M.sc,k0.yzw))*rayScale;pgHasEnergy=true;}pc.x=pgConservedEnergy/rayScale;}
      bool accepted=false;
      for(int pass=0;pass<uRootSteps;pass++){vec4 meanK;pgHRK(rayPair,chart,z,pc,dt,Z,momentum,meanK);end=pgMetric(rayPair,chart,Z);K=pgRaise(end,momentum);
        if(stationary&&!pgConstrain(end,si,momentum,(2.*uRayMix-uRayMix*uRayMix)/(rayScale*rayScale),K)){dt*=.5;continue;}
        if(pgInside(chart,Z.yzw)){accepted=true;break;}
        // Form the dense polynomial from the RK mean derivative. Subtracting
        // Z-z here would lose small increments at large clocks/azimuths.
        vec4 A=3.*meanK-2.*kc-K,B=kc+K-2.*meanK;
        float lo=0.,hi=1.;for(int attempt=0;attempt<uProperLimits.w;attempt++){float mid=(lo+hi)*.5;vec4 point=z+dt*mid*(kc+mid*(A+mid*B));if(pgInside(chart,point.yzw))lo=mid;else hi=mid;}
        // Locate the chart event on the already computed dense curve.
        // Do NOT run the four Hamilton stages again just to land on a seam.
        vec4 hit=z+dt*hi*(kc+hi*(A+hi*B));
        K=kc+hi*(2.*A+3.*hi*B);
        Z=hit;dt*=hi;end=pgMetric(rayPair,chart,Z);
        if(stationary){momentum=pgMomentum(end,K);momentum.x=pgConservedEnergy/rayScale;if(!pgConstrain(end,si,momentum,(2.*uRayMix-uRayMix*uRayMix)/(rayScale*rayScale),K)){dt*=.5;continue;}}
        accepted=true;break;
      }
      if(!accepted){failed=true;break;}
      vec4 frame=pgFrame(end,K);float err=abs(pmDot(frame,frame)-pmDot(k0,k0))/max(dot(k0,k0),1.e-10);maxError=max(maxError,err);
      if(!finite1(frame.x)||!finite3(frame.yzw)||err>.025){failed=true;break;}
      if(chart!=3){vec3 chord=(Z.yzw-q)/max(dt,1.e-12);float chordTime=(Z.x-rayTime)/max(dt,1.e-12);float bodyHit=scene4(chart,q,chord,rayTime,chordTime);if(bodyHit<=dt){shadeObjectHit(vec4(chordTime,chord),rayScale,lengthRay,bodyHit,col,sourceEnergy);done=true;break;}}
      q=Z.yzw;rayTime=Z.x;float speed=length(frame.yzw);if(!(speed>1.e-10)){failed=true;break;}v=frame.yzw/speed;rayDT=frame.x/speed;rayScale*=speed;lengthRay+=dt;rimLength+=dt;rimSteps++;
