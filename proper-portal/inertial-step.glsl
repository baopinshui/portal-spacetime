      if(uProperPairs[rayPair]==0&&chart==3){
        vec3 sc=pgStaticScale(q),kc=v/sc;
        if(abs(q.x)>=L-2.e-5*uParams.z&&q.x*kc.x>0.){q.x=sign(q.x)*L;throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q.x>0.?1:0);events++;continue;}
        if(abs(q.y)>=HALFPI-2.e-6&&q.y*kc.y>0.){rimToFace(chart,q,v,sign(q.y));events++;continue;}
        vec3 Q,V;pgStaticTransit(q,v,rayDT,uBudget-iter,Q,V,dt,pgStepCount);
        Z=vec4(rayTime+rayDT*dt,Q);frame=vec4(rayDT,V);
        float err=abs(dot(frame.yzw,frame.yzw)-dot(v,v))/max(rayDT*rayDT+dot(v,v),1.e-10);maxError=max(maxError,err);
      }else{
