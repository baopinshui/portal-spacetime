// c*t and c*tau, same epoch as the original flight. q=1/2 is the
// fixed atlas transition, independent of the radius k(tau) below.
float tc(float sec){return sec/uInvC;}
float secB(float t){return t*uInvC;}
float qGamma(){return inversesqrt(1.-.36*uInvC*uInvC);}
float properStop(){return uInvC>.1?STOP:11.;}
float brakeP(float x){return uInvC>.1?STOPP:9.+2.*x;}
float brakeX(float b){return uInvC>.1?STOPX:.5*(b-9.);}
float coastZ(float t){return .6*t;}
float brakeZ(float x){return 5.4+1.2*x*(1.+x*x*x*(-2.5+x*(3.-x)));}
float brakeV(float x){return .6*(1.-x*x*x*(10.+x*(-15.+6.*x)));}
float brakeD(float x){return -9.*x*x*(1.-x)*(1.-x);}
float brakeDD(float x){return -9.*x*(1.-x)*(1.-2.*x);}
vec2 bore(float p){
 float x=(p*uInvC-properStop())/6.;
 if(x<=0.)return vec2(.5,0.);
 if(x>=1.)return vec2(1.,0.);
 return vec2(.75-.25*cos(3.14159265359*x),.1308996939*uInvC*sin(3.14159265359*x));
}
vec2 opening(float t){
 float x=(t*uInvC-properStop())/6.;
 if(x<=0.)return vec2(2.*t,.5);
 if(x>=1.)return vec2(t+tc(properStop()+2.48528137424),1.);
 float w=1.57079632679*x;
 return vec2(tc(2.*properStop()+5.40189789694*atan(1.41421356237*sin(w),cos(w))),bore(t).x);
}
vec4 aperture(float t){
 float x=t*uInvC-2.*properStop();
 if(x<=0.)return vec4(.5,.5*t,0.,0.);
 if(x>=8.48528137424)return vec4(1.,t-tc(properStop()+2.48528137424),0.,0.);
 float w=x*.1851201224233;
 float b=2.*atan(.70710678118*sin(w),cos(w)),k=.75-.25*cos(b),f=.5235987755983*uInvC;
 return vec4(k,tc(properStop()+b*1.9098593171),.25*f*sin(b),.25*f*f*k*cos(b));
}
vec4 boostZ(vec4 x,float v){float g=inversesqrt(1.-v*v);return vec4(g*(x.x+v*x.w),x.yz,g*(x.w+v*x.x));}
float magn(int j){return j==0?1.:(j<0?2.:.5);}
vec4 liftK(vec4 V,int j){return j==0?V:boostZ(V,float(j)*.6*uInvC);}
vec4 liftX(vec4 X,int j){return magn(j)*liftK(X,j);}
void moveBank(int j,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 if(j==0)return;
 vec4 X=liftX(vec4(t,q),j),K=liftK(vec4(kt,v),j);
 float d=length(K.yzw);
 t=X.x;q=X.yzw;kt=-1.;v=K.yzw/d;scale*=d/magn(j);
}
// Raw atlas representative for an event in E (0) or Q (1).
int bank(int m,vec4 Y){
 float rr=dot(Y.yz,Y.yz);
 if(m==0)return Y.w>0.&&rr<4.?1:0;
 if(rr>=4.)return 1;
 return rr<1.&&Y.w>.6*(Y.x*uInvC)?-1:0;
}
// Fermi simultaneity on the smooth C3 braking arc. The three fixed
// corrections solve one event only, with no geodesic replay.
vec4 properEvent(vec4 Y,out float beta){
 float t=Y.x*uInvC;
 if(t>=11.){beta=0.;return vec4(Y.x+tc(properStop()-11.),Y.yz,Y.w-6.);}
 if(t<=9.+.6*uInvC*uInvC*(Y.w-5.4)){
   beta=.6*uInvC;return boostZ(Y,-beta);
 }
 float x=.5*(t-9.);
 for(int i=0;i<3;i++){
   float dz=Y.w-brakeZ(x),b=brakeV(x)*uInvC;
   x-=.5*((9.+2.*x-t)+b*uInvC*dz)/(1.-b*b+brakeD(x)*uInvC*uInvC*dz);
 }
 beta=brakeV(x)*uInvC;
 return vec4(tc(brakeP(x)),Y.yz,(Y.w-brakeZ(x))*sqrt(1.-beta*beta));
}
vec4 stopCentre(float p,out float beta){
 float s=p*uInvC;
 if(s>=properStop()){beta=0.;return vec4(p+tc(11.-properStop()),0.,0.,6.);}
 if(s<=9./qGamma()){beta=.6*uInvC;return boostZ(vec4(p,0.,0.,0.),beta);}
 float x=brakeX(s);beta=brakeV(x)*uInvC;
 return vec4(tc(9.+2.*x),0.,0.,brakeZ(x));
}
vec2 properAccel(float p){
 float u=p*uInvC;
 if(u<=9./qGamma()||u>=properStop())return vec2(0.);
 float x=brakeX(u),v=brakeV(x)*uInvC,g=inversesqrt(1.-v*v),d=brakeD(x)*uInvC*uInvC;
 return g*g*g*vec2(d,g*(brakeDD(x)*uInvC*uInvC*uInvC+3.*v*g*g*d*d));
}
bool separated(int m,float p){return p*uInvC>(m==0?8.:4.);}

