 vec3 origin=eye,rd=dir;
 Gate g=mouth(true),other=mouth(false);
 float px=2.*focal/size.y*dot(dir,basis[2]);
 float rim=0.,depth=100.,scaleRay=1.;
 bool portal=false;
 if(study.x>.5){
   for(int side=0;side<2;side++){
     Gate a=mouth(side==0),b=mouth(side!=0);
     vec3 e=(eye-a.p)*a.b, v=dir*a.b;
     if(abs(v.y)<1.e-6)continue;
     float t=-e.y/v.y;
     vec3 local=e+t*v;
     float edge=(length(local.xz)-a.r);
     if(t<=0.||edge>px*t*5.)continue;
     vec3 radial=normalize(vec3(local.x,0.,local.z));
     float dist=abs(edge)/length(radial+vec3(0.,-dot(radial,v)/v.y,0.))/(px*t);
     rim=1.-smoothstep(2.2,4.,dist);
     if(edge<0.){
       portal=true;
       scaleRay=b.r/a.r;depth=t;
       origin=b.p+b.b*local*scaleRay;rd=b.b*v;
     }
   }
 }
 Hit h=trace(origin,rd);
