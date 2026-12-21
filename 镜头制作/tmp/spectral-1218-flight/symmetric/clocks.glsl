// In each inertial development t denotes ct. s is the proper length
// of one laboratory second at B. The growth clock mirrors contraction.
const float VEL=.2, Q=1./3., A0=5., DURATION=8., START=7.5;
const float HS=.5*(1.+Q), HA=.5*(1.-Q), SQ=.5773502691896258;
const float PI0=3.141592653589793;
float flightEpoch(){return 0.;}
float flightSecond(){return sqrt(1./(uInvC*uInvC)-VEL*VEL);}
vec2 atLocal(int m,float t){
 if(m==0)return vec2(1.,0.);
 float s=flightSecond(),x=(abs(t)/s-A0)/DURATION;
 if(x<=0.)return vec2(Q,0.);
 if(x>=1.)return vec2(1.,0.);
 float a=PI0*x;
 return vec2(HS-HA*cos(a),sign(t)*HA*PI0/(DURATION*s)*sin(a));
}
vec2 intoCommon(int m,float t){
 if(m==0)return vec2(t,1.);
 float s=flightSecond(),x=(abs(t)/s-A0)/DURATION;
 if(x<=0.)return vec2(t/Q,Q);
 if(x>=1.)return vec2(t+sign(t)*s*(A0*(1./Q-1.)+DURATION*(1./SQ-1.)),1.);
 float a=PI0*.5*x;
 return vec2(sign(t)*s*(A0/Q+2.*DURATION/(SQ*PI0)*atan(sin(a),SQ*cos(a))),atLocal(1,t).x);
}
vec4 fromCommon(int m,float t){
 if(m==0)return vec4(1.,t,0.,0.);
 float s=flightSecond(),x=(abs(t)/s-A0/Q)*SQ/DURATION;
 if(x<=0.)return vec4(Q,Q*t,0.,0.);
 if(x>=1.)return vec4(1.,t-sign(t)*s*(A0*(1./Q-1.)+DURATION*(1./SQ-1.)),0.,0.);
 float a=.5*PI0*x,b=2.*atan(SQ*sin(a),cos(a)),k=HS-HA*cos(b),w=PI0/(s*DURATION);
 return vec4(k,sign(t)*(s*A0+b/w),sign(t)*HA*w*sin(b),HA*w*w*k*cos(b));
}
bool separated(int m,float t){return t*uInvC>(m==0?START:Q*START);}
vec4 liftK(vec4 k,int j){
 if(j==0)return k;
 float beta=float(j)*VEL*uInvC,g=inversesqrt(1.-beta*beta);
 return vec4(g*(k.x+beta*k.w),k.yz,g*(k.w+beta*k.x));
}
float ratioG(int j){return j>0?Q:j<0?1./Q:1.;}
vec4 liftX(vec4 X,int j){return ratioG(j)*liftK(X,j);}
void moveBank(int j,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 if(j==0)return;
 vec4 X=liftX(vec4(t,q),j),K=liftK(vec4(kt,v),j);
 float d=length(K.yzw);
 t=X.x;q=X.yzw;v=K.yzw/d;kt=-1.;scale*=d/ratioG(j);
}
int bank(int m,vec4 X){
 float rr=dot(X.yz,X.yz);
 if(m==0)return X.w>0.&&rr<4.?1:0;
 if(rr>=4.)return 1;
 return rr<4.*Q*Q&&X.w>VEL*(X.x*uInvC)?-1:0;
}
bool pocketSide(vec4 X){
 float rr=dot(X.yz,X.yz);
 return X.w>0.&&rr<4.&&(rr>4.*Q*Q||X.w<VEL*X.x*uInvC);
}
