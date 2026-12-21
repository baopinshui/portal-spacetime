uniform mat3 filmR;
uniform vec3 filmB,filmV,filmW,filmA,filmWd,filmJ;
PC pmControls(int m,float t){
 PC C;float f=m==1?uInvC:0.;C.a=(filmA+filmJ*t*uInvC)*f*f;C.w=(filmW+filmWd*t*uInvC)*f;
 C.ad=filmJ*f*f*f;C.wd=filmWd*f*f;return C;
}
vec3 pmRotate(vec3 v,vec3 axis,float angle){
 float c=cos(angle),s=sin(angle);return v*c+s*cross(axis,v)+(1.-c)*dot(axis,v)*axis;
}
PM pmAt(int m,float t){
 PM P;PC C=pmControls(m,t);P.a=C.a;P.w=C.w;
 if(m==0){P.z=vec4(t,-3.,0.,0.);P.F=mat4(1.);return P;}
 // Light takes below one microsecond to cross the set. Evaluate the
 // local orbit and boosted tetrad at that retarded time, in seconds.
 float dt=t*uInvC;vec3 wh=filmW+.5*dt*filmWd;float speed=length(wh);
 mat3 R=filmR;
 if(speed>0.)for(int j=0;j<3;j++)R[j]=filmR*pmRotate(mat3(1.)[j],wh/speed,dt*speed);
 vec3 acc=filmR*filmA,vel=(filmV+dt*acc)*uInvC;
 P.z=vec4(t,filmB+dt*(filmV+.5*dt*acc));
 P.F=mat4(boost4(vec4(1.,0.,0.,0.),vel),boost4(vec4(0.,R[0]),vel),
      boost4(vec4(0.,R[1]),vel),boost4(vec4(0.,R[2]),vel));return P;
}
