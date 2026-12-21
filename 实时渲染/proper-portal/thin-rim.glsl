// Regular a/h=pi/2 edge blow-up. All powers of h cancel analytically.
void prFlow(int chart,vec4 z,vec4 p,vec2 lapses,vec3 W0,vec3 W1,out vec4 dz,out vec4 dp){
 bool rim=chart==3;float sigma=rim?z.y:z.w,sg=chart==2?-1.:1.,sn=sin(sigma),cs=cos(sigma),b=HALFPI-cs,cb=cos(z.z),sb=sin(z.z),x=clamp((sigma+HALFPI)/PI,0.,1.),f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)/PI;
 vec3 W=mix(W0,W1,f),Wd=(W1-W0)*df,Z0=rim?vec3(sn*cb,0.,sb):vec3(1.,0.,0.),Z1=rim?vec3(-b*sb,0.,b*sn*cb):vec3(0.,1.,0.),Z2=rim?vec3(0.,1.,0.):vec3(0.,0.,sg),sc2=rim?vec3(1.,b*b,1.):vec3(1.);
 float N=mix(lapses.x,lapses.y,f),Nd=(lapses.y-lapses.x)*df;vec3 beta=vec3(dot(Z0,W),dot(Z1,W),dot(Z2,W))/sc2;float kt=(dot(beta,p.yzw)-p.x)/(N*N);vec3 K=p.yzw/sc2,v=K-beta*kt,V=Z0*K.x+Z1*K.y+Z2*K.z;
 dz=vec4(kt,v);dp=vec4(0.);float along=kt*dot(V,Wd)-N*Nd*kt*kt;
 if(rim){vec3 J0=vec3(cs*cb,0.,0.)*K.x+vec3(-sn*sb,0.,(sn*sn+b*cs)*cb)*K.y,J1=vec3(-sn*sb,0.,cb)*K.x+vec3(-b*cb,0.,-b*sn*sb)*K.y;dp.y=along+kt*dot(W,J0)+b*sn*(v.y*v.y-kt*kt*beta.y*beta.y);dp.z=kt*dot(W,J1);}else dp.w=along;
}

void prRK(int chart,vec4 z,vec4 p,float h,vec2 L,vec3 A,vec3 B,out vec4 Z,out vec4 P){vec4 sx=vec4(0.),sp=vec4(0.),px=vec4(0.),pp=vec4(0.);for(int j=0;j<uProperStages;j++){float a=j==0?0.:j==3?1.:.5,w=j==0||j==3?1.:2.;vec4 dx,dp;prFlow(chart,z+h*a*px,p+h*a*pp,L,A,B,dx,dp);sx+=w*dx;sp+=w*dp;px=dx;pp=dp;}Z=z+h*sx/6.;P=p+h*sp/6.;}
bool prScatter(vec2 lapses,vec3 W0,vec3 W1,inout vec4 K,int side,out int target){
 float L=side==0?lapses.x:lapses.y;vec3 W=side==0?W0:W1,relative=K.yzw-W*K.x/L;float n=length(relative.xz);if(n==0.)return false;
 float cap=side==0?-1.:1.,pt=-L*K.x+dot(W,K.yzw),sg=-sign(relative.z);int chart;vec4 z,p;
 if(relative.x<0.){chart=3;float beta=atan(-relative.z,-relative.x);z=vec4(0.,cap*HALFPI,beta,0.);p=vec4(pt,cap*(cos(beta)*K.y+sin(beta)*K.w),HALFPI*(-sin(beta)*K.y+cos(beta)*K.w),K.z);}
 else{if(sg==0.)return false;chart=sg>0.?1:2;z=vec4(0.,-relative.x*HALFPI/abs(relative.z),0.,cap*HALFPI);p=vec4(pt,K.y,K.z,sg*cap*K.w);}
 W0.z=-W0.z;
 bool done=false;
 for(int j=0;j<uProperLimits.y;j++){
  vec4 dz,dp;prFlow(chart,z,p,lapses,W0,W1,dz,dp);int si=chart==3?1:3;float s=z[si],ds=dz[si],b=HALFPI-cos(s);
  if(j>0&&abs(s)>=HALFPI-1.e-6&&s*ds>0.){z[si]=sign(s)*HALFPI;target=s>0.?1:0;done=true;break;}
  if(chart==3&&abs(z.z)>=HALFPI-1.e-6&&z.z*dz.z>0.){float face=sign(z.z);p=vec4(p.x,-face*p.z/b,p.w,p.y);z=vec4(z.x,0.,z.w,z.y);chart=face>0.?1:2;continue;}
  if(chart!=3&&z.y>=-1.e-6&&dz.y>0.){float face=chart==1?1.:-1.;p=vec4(p.x,p.w,-face*b*p.y,p.z);z=vec4(z.x,z.w,face*HALFPI,z.z);chart=3;continue;}
  float distance=abs(ds)>1.e-10?(HALFPI-sign(ds)*s)/abs(ds):FAR;
  if(chart==3&&abs(dz.z)>1.e-10)distance=min(distance,(HALFPI-sign(dz.z)*z.z)/abs(dz.z));
  if(chart!=3&&dz.y>1.e-10)distance=min(distance,-z.y/dz.y);
  float step=min(.035/max(length(dz),1.),max(1.e-7,.85*distance));vec4 Z,P;prRK(chart,z,p,step,lapses,W0,W1,Z,P);z=Z;p=P;
 }
 if(!done)return false;
 vec4 dz,dp;prFlow(chart,z,p,lapses,W0,W1,dz,dp);float Lend=target==0?lapses.x:lapses.y;vec3 Wend=target==0?W0:W1,sp;
 if(chart==3)sp=vec3(sin(z.y)*cos(z.z),0.,sin(z.z))*dz.y+HALFPI*vec3(-sin(z.z),0.,sin(z.y)*cos(z.z))*dz.z+vec3(0.,dz.w,0.);else sp=vec3(dz.y,dz.z,(chart==1?1.:-1.)*dz.w);
 K=vec4(Lend*dz.x,Wend*dz.x+sp);if(target==0)K.w=-K.w;return true;
}
