// One half-period of contraction in B proper time; T=0 at coincidence.
float flightEpoch(){return uEpochSeconds/uInvC;}
float flightSecond(){return sqrt(1./(uInvC*uInvC)-.36);}
vec2 atLocal(int m,float t){
 if(m==0)return vec2(1.,0.);
 float s=flightSecond(),u=(t+flightEpoch())/s;
 if(u<=-10.)return vec2(1.,0.);
 if(u>=-6.)return vec2(.5,0.);
 float x=.7853981633974483*(u+10.);
 return vec2(.75+.25*cos(x),-.19634954084936*sin(x)/s);
}
vec2 intoCommon(int m,float t){
 if(m==0)return vec2(t,1.);
 float e=flightEpoch(),s=flightSecond(),u=(t+e)/s;
 if(u>=-6.)return vec2(t*2.+e,.5);
 if(u<=-10.)return vec2(t-7.65685424949*s,1.);
 float a=.392699081698724*(u+10.);
 return vec2((3.60126526463*atan(.70710678118*sin(a),cos(a))-17.65685424949)*s-e,atLocal(m,t).x);
}
vec4 fromCommon(int m,float t){
 if(m==0)return vec4(1.,t,0.,0.);
 float e=flightEpoch(),s=flightSecond(),u=(t+e)/s;
 if(u>=-12.)return vec4(.5,.5*(t-e),0.,0.);
 if(u<=-17.65685424949)return vec4(1.,t+7.65685424949*s,0.,0.);
 float a=(u+17.65685424949)*.277680183635;
 float b=2.*atan(1.41421356237*sin(a),cos(a)),w=.7853981633974483/s;
 float l=.75+.25*cos(b);
 return vec4(l,b/w-10.*s-e,-.25*w*sin(b),-.25*w*w*l*cos(b));
}
