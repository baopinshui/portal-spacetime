// Finite-thickness branch reference in sigma=s/h and xi=lambda/h.
// Every explicit 1/h has been cancelled. Full time/position dependence remains.
void pfFlow(int pair,float face,float h,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
 float x=clamp((z.w+HALFPI)/PI,0.,1.),f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)/PI;
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),ad=mix(A.ad,B.ad,f),wd=mix(A.wd,B.wd,f),rho=vec3(z.yz,face*h*z.w),W=cross(w,rho),Es=vec3(0.,0.,face),beta=vec3(W.xy,face*W.z),K=vec3(p.yz,face*p.w);
 float N=1.+dot(a,rho),kt=(dot(beta,p.yzw)-p.x)/(N*N);vec3 v=p.yzw-beta*kt,Wd=df*cross(B.w-A.w,rho)+h*cross(w,Es);float Nd=df*dot(B.a-A.a,rho)+h*dot(a,Es);
 dz=vec4(h*kt,h*v.xy,v.z);dp=vec4(h*(kt*dot(K,cross(wd,rho))-N*dot(ad,rho)*kt*kt),h*(kt*dot(K,cross(w,vec3(1.,0.,0.)))-N*a.x*kt*kt),h*(kt*dot(K,cross(w,vec3(0.,1.,0.)))-N*a.y*kt*kt),kt*dot(K,Wd)-N*Nd*kt*kt);
}

bool pfBranch(int mouth,vec4 X,vec4 worldK,float h,out int target,out vec4 outgoing,out float delay){
 // One localization call site, including the initial estimate. D3D inlines
 // the trajectory evaluator; duplicating it also duplicates its Newton loops.
 PM frame;vec4 event,local;float back=0.;
 for(int n=0;n<uProperStages+1;n++){event=pmLocate(mouth,X-back*worldK,frame);local=pmCoordinateK(frame,event.yzw,worldK);if(abs(local.w)<1.e-8)return false;if(n==0)back=HALFPI*h/abs(local.w);else back+=(abs(event.w)-HALFPI*h)/(sign(event.w)*local.w);}
 vec4 glued=glueFour(mouth,event,true),K=glueFour(mouth,pmInverse(frame,worldK),true);if(length(glued.yz)>uParams.x-3.*h)return false;
 int pair=mouth/2,side=mouth%2;float cap=side==0?-1.:1.,face=sign(glued.w);PC C;if(side==0)C=pmControls(mouth,event.x);else C=pgControlB(pair,event.x);vec3 y=glued.yzw,W=cross(C.w,y);float L=1.+dot(C.a,y);vec4 z=vec4(event.x,glued.yz,cap*HALFPI),p=vec4(-L*K.x+dot(W,K.yzw),K.yz,cap*face*K.w);
 bool done=false;vec4 dz=vec4(0.),dp=vec4(0.);
 for(int n=0;n<uProperLimits.y;n++){
  // Boundary checking, RK stage zero and the final outgoing derivative share
  // one evaluation. Bound momentum changes as well as displacement: near a
  // turning point dz.w vanishes while dp.w still drives the reversal. The
  // affine-scale-invariant cap resolves the quintic layer even when both
  // first derivatives vanish near a tangent exit.
  float step=0.;vec4 sx=vec4(0.),sp=vec4(0.),px=vec4(0.),pp=vec4(0.);
  for(int j=0;j<uProperStages;j++){
   float alpha=j==0?0.:j==3?1.:.5,weight=j==0||j==3?1.:2.;
   pfFlow(pair,face,h,z+step*alpha*px,p+step*alpha*pp,dz,dp);
   if(j==0){
    if(n>0&&abs(z.w)>=HALFPI-2.e-6&&z.w*dz.w>0.){done=true;break;}
    if(length(z.yz)>=uParams.x)return false;
    float distance=abs(dz.w)>1.e-10?(HALFPI-sign(dz.w)*z.w)/abs(dz.w):FAR;
    step=min(.045/max(abs(dz.w),1.e-7),.025/max(length(dz.xyz),1.e-8));step=min(step,.025/max(length(dp),1.e-8));step=min(step,.5/max(length(p),1.e-7));step=min(step,max(1.e-7,.85*distance));
   }
   sx+=weight*dz;sp+=weight*dp;px=dz;pp=dp;
  }
  if(done)break;
  z+=step*sx/6.;p+=step*sp/6.;
 }
 if(!done)return false;
 target=z.w>0.?1:0;
 PC end;if(target==0)end=pmControls(2*pair,z.x);else end=pgControlB(pair,z.x);
 vec3 ey=vec3(z.yz,face*HALFPI*h),ew=cross(end.w,ey);float el=1.+dot(end.a,ey);
 outgoing=vec4(el*dz.x/h,ew*dz.x/h+vec3(dz.yz/h,face*sign(z.w)*dz.w));delay=z.x-glued.x;return true;
}
bool pfResolve(int mouth,vec4 X,vec4 K,out int target){int first=-1;bool ok=true;float previousDelay=FAR;vec4 previous=vec4(0.);for(int pass=0;pass<uProperStages-1;pass++){float h=min(1.,uParams.x)*.002*pow(.3,float(pass));int side=-1;vec4 outgoing;float delay;bool done=pfBranch(mouth,X,K,h,side,outgoing,delay);if(!done){ok=false;break;}if(pass==0)first=side;else if(side!=first||abs(delay)>previousDelay*.9+2.e-6)ok=false;if(pass==uProperStages-2&&length(outgoing-previous)>.04*max(1.,length(K)))ok=false;previous=outgoing;previousDelay=abs(delay);}target=first;return ok;}
