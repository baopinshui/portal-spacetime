// Lab time and Fermi time are odd under (t,z) -> (-t,-z).
// In the arc x=(|t|-13)/2, v=.2*(1-smoothstep5(x)).
float tc(float t){return t/uInvC;}
float properStop(){return uInvC>.1?STOP:15.;}
float brakeP(float x){return uInvC>.1?STOPP:13.+2.*x;}
float brakeX(float b){return uInvC>.1?STOPX:.5*(b-13.);}
float brakeZ(float x){return 2.6+.4*x*(1.+x*x*x*(-2.5+x*(3.-x)));}
float brakeV(float x){return VEL*(1.-x*x*x*(10.+x*(-15.+6.*x)));}
float brakeD(float x){return -3.*x*x*(1.-x)*(1.-x);}
float brakeDD(float x){return -3.*x*(1.-x)*(1.-2.*x);}
vec4 boostZ(vec4 V,float b){
 float g=inversesqrt(1.-b*b);
 return vec4(g*(V.x+b*V.w),V.yz,g*(V.w+b*V.x));
}
vec4 properEvent(vec4 Y,out float beta){
 float s=Y.x<0.?-1.:1., t=abs(Y.x)*uInvC, z=s*Y.w;
 if(t>=15.){beta=0.;return vec4(Y.x+s*tc(properStop()-15.),Y.yz,Y.w-s*2.8);}
 float first=13.+VEL*uInvC*uInvC*(z-2.6);
 if(t<=first){beta=VEL*uInvC;return liftK(Y,-1);}
 float x=(t-first)/(15.-first);
 for(int i=0;i<3;i++){
   float d=z-brakeZ(x),b=brakeV(x)*uInvC;
   x-=.5*((13.+2.*x-t)+b*uInvC*d)/(1.-b*b+brakeD(x)*uInvC*uInvC*d);
 }
 beta=brakeV(x)*uInvC;
 return vec4(s*tc(brakeP(x)),Y.yz,(Y.w-s*brakeZ(x))*sqrt(1.-beta*beta));
}
vec4 stopCentre(float p,out float beta){
 float t=abs(p)*uInvC,s=sign(p);
 if(t>=properStop()){beta=0.;return vec4(p+s*tc(15.-properStop()),0.,0.,s*2.8);}
 if(abs(p)<=13.*flightSecond()){beta=VEL*uInvC;return liftK(vec4(p,0.,0.,0.),1);}
 float x=brakeX(t);beta=brakeV(x)*uInvC;
 return s*vec4(tc(13.+2.*x),0.,0.,brakeZ(x));
}
vec2 properAccel(float p){
 float t=abs(p)*uInvC;
 if(abs(p)<=13.*flightSecond()||t>=properStop())return vec2(0.);
 float x=brakeX(t),b=brakeV(x)*uInvC,g=inversesqrt(1.-b*b),d=brakeD(x)*uInvC*uInvC;
 return g*g*g*vec2(sign(p)*d,g*(brakeDD(x)*uInvC*uInvC*uInvC+3.*b*g*g*d*d));
}
