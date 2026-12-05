// Proper-clock trajectories. Cycles translate events, never reset their clock.
uniform sampler2D uProperTable;
uniform vec4 uProperRanges[16],uProperLower[16],uProperUpper[16],uProperCycle[16],uProperMeta[16];
uniform int uProperPairs[8],uProperStages,uProperPasses;
uniform int uProperSteady[16],uProperConstant[16];
uniform ivec4 uProperLimits;
float pmDot(vec4 a,vec4 b){return dot(a,b)-2.*a.x*b.x;}
struct PM{vec4 z;mat4 F;vec3 a,w;};
struct PC{vec3 a,w,ad,wd;};
vec4 pmTex(int row,int col){return texelFetch(uProperTable,ivec2(col,row),0);}
bool pmConstantSpan(int m,float t,out float begin,out float end){
 vec4 r=uProperRanges[m];float period=(r.y-1.)*r.w,cycle=uProperMeta[m].x>.5?floor((t-r.z)/period):0.,u=(t-r.z-cycle*period)/r.w;
 if(u<0.||u>r.y-1.)return false;
 int row=int(r.x)+min(int(floor(u)),int(r.y)-2);vec4 a=pmTex(row,16),w=pmTex(row,17);
 if((u-a.w)*abs(w.w)>1.){row++;a=pmTex(row,16);w=pmTex(row,17);}
 if(w.w>=0.)return false;
 begin=r.z+cycle*period+a.w*r.w;end=begin-r.w/w.w;return true;
}
vec4 pmHerm(vec4 a,vec4 b,vec4 da,vec4 db,float h,float x){float xx=x*x,xxx=xx*x;return (2.*xxx-3.*xx+1.)*a+(xxx-2.*xx+x)*h*da+(-2.*xxx+3.*xx)*b+(xxx-xx)*h*db;}
vec3 pmHermD(vec3 a,vec3 b,vec3 da,vec3 db,float h,float x){return (6.*x*x-6.*x)*(a-b)/h+(3.*x*x-4.*x+1.)*da+(3.*x*x-2.*x)*db;}
float pmPhase(int m,float t,out float cycle){vec4 r=uProperRanges[m];cycle=uProperMeta[m].x>.5?floor((t-r.z)/((r.y-1.)*r.w)):0.;return t-cycle*(r.y-1.)*r.w;}
PC pmControls(int m,float t){PC C;C.a=vec3(0.);C.w=vec3(0.);C.ad=vec3(0.);C.wd=vec3(0.);vec4 info=uProperRanges[m];if(info.y<2.)return C;if(uProperConstant[m]!=0){C.a=pmTex(int(info.x),9).xyz;C.w=pmTex(int(info.x),10).xyz;return C;}float cycle;t=pmPhase(m,t,cycle);float u=(t-info.z)/info.w;if(u<0.||u>info.y-1.)return C;int j=clamp(int(floor(u)),0,int(info.y)-2),row=int(info.x)+j;float x=clamp(u-float(j),0.,1.);vec4 a=pmTex(row,9),b=pmTex(row+1,9),da=pmTex(row,11),db=pmTex(row+1,11),w=pmTex(row,10),v=pmTex(row+1,10),dw=pmTex(row,12),dv=pmTex(row+1,12);C.a=pmHerm(a,b,da,db,info.w,x).xyz;C.w=pmHerm(w,v,dw,dv,info.w,x).xyz;C.ad=pmHermD(a.xyz,b.xyz,da.xyz,db.xyz,info.w,x);C.wd=pmHermD(w.xyz,v.xyz,dw.xyz,dv.xyz,info.w,x);return C;}
vec3 pmRotate(vec3 v,vec3 axis,float angle){float c=cos(angle),s=sin(angle),inv=inversesqrt(c*c+s*s);c*=inv;s*=inv;return c*v+s*cross(axis,v)+(1.-c)*dot(axis,v)*axis;}
PM pmAt(int m,float t){PM P;vec4 info=uProperRanges[m];P.a=vec3(0.);P.w=vec3(0.);
 if(info.y<2.){P.F=mat4(mouthWorldFour(m,vec4(1.,0.,0.,0.)),mouthWorldFour(m,vec4(0.,1.,0.,0.)),mouthWorldFour(m,vec4(0.,0.,1.,0.)),mouthWorldFour(m,vec4(0.,0.,0.,1.)));P.z=vec4(0.,center(m))+(t-mouthClock(m))*P.F[0];return P;}
 if(uProperSteady[m]!=0){int first=int(info.x);P.w=pmTex(first,10).xyz;vec3 axis=normalize(P.w);float angle=mod(length(P.w)*(t-info.z),2.*PI);mat4 F=mat4(pmTex(first,1),pmTex(first,2),pmTex(first,3),pmTex(first,4));P.F=mat4(F[0],F*vec4(0.,pmRotate(vec3(1.,0.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,1.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,0.,1.),axis,angle)));P.z=vec4(0.,center(m))+(t-mouthClock(m))*F[0];return P;}
 float cycle,phase=pmPhase(m,t,cycle),u=(phase-info.z)/info.w;int n=int(info.y),first=int(info.x),j=clamp(int(floor(u)),0,n-2),row=first+j;float x=clamp(u-float(j),0.,1.);
 if(uProperMeta[m].z>.5){vec3 axis=pmTex(first,14).xyz;vec4 angular=pmHerm(pmTex(row,13),pmTex(row+1,13),vec4(dot(pmTex(row,10).xyz,axis),0.,0.,0.),vec4(dot(pmTex(row+1,10).xyz,axis),0.,0.,0.),info.w,x);float angle=mod(uProperSteady[m]!=0?dot(pmTex(first,10).xyz,axis)*(t-info.z):angular.x+cycle*uProperMeta[m].w,2.*PI);mat4 F=mat4(pmTex(first,1),pmTex(first,2),pmTex(first,3),pmTex(first,4));P.F=mat4(F[0],F*vec4(0.,pmRotate(vec3(1.,0.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,1.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,0.,1.),axis,angle)));P.z=vec4(0.,center(m))+(t-mouthClock(m))*F[0];if(u>=0.&&u<=float(n-1))P.w=pmHerm(pmTex(row,10),pmTex(row+1,10),pmTex(row,12),pmTex(row+1,12),info.w,x).xyz;return P;}
 if(uProperMeta[m].x<.5&&(u<=0.||u>=float(n-1))){row=first+(u<=0.?0:n-1);P.F=mat4(pmTex(row,1),pmTex(row,2),pmTex(row,3),pmTex(row,4));P.z=pmTex(row,0)+(t-info.z-float(row-first)*info.w)*P.F[0];return P;}
 P.z=pmHerm(pmTex(row,0),pmTex(row+1,0),pmTex(row,1),pmTex(row+1,1),info.w,x)+cycle*uProperCycle[m];
 P.F[0]=pmHerm(pmTex(row,1),pmTex(row+1,1),pmTex(row,5),pmTex(row+1,5),info.w,x);
 P.F[1]=pmHerm(pmTex(row,2),pmTex(row+1,2),pmTex(row,6),pmTex(row+1,6),info.w,x);
 P.F[2]=pmHerm(pmTex(row,3),pmTex(row+1,3),pmTex(row,7),pmTex(row+1,7),info.w,x);
 P.F[3]=pmHerm(pmTex(row,4),pmTex(row+1,4),pmTex(row,8),pmTex(row+1,8),info.w,x);
 P.F[0]/=sqrt(max(-pmDot(P.F[0],P.F[0]),1.e-20));
 vec4 e=P.F[1]+pmDot(P.F[1],P.F[0])*P.F[0];P.F[1]=e/sqrt(max(pmDot(e,e),1.e-20));
 e=P.F[2]+pmDot(P.F[2],P.F[0])*P.F[0];e-=pmDot(e,P.F[1])*P.F[1];P.F[2]=e/sqrt(max(pmDot(e,e),1.e-20));
 e=P.F[3]+pmDot(P.F[3],P.F[0])*P.F[0];e-=pmDot(e,P.F[1])*P.F[1];e-=pmDot(e,P.F[2])*P.F[2];P.F[3]=e/sqrt(max(pmDot(e,e),1.e-20));
 P.a=pmHerm(pmTex(row,9),pmTex(row+1,9),pmTex(row,11),pmTex(row+1,11),info.w,x).xyz;P.w=pmHerm(pmTex(row,10),pmTex(row+1,10),pmTex(row,12),pmTex(row+1,12),info.w,x).xyz;return P;
}
vec4 pmInverse(PM P,vec4 k){return vec4(-pmDot(P.F[0],k),pmDot(P.F[1],k),pmDot(P.F[2],k),pmDot(P.F[3],k));}
// Fermi-time Newton only needs z, U and dU/dtau. Interpolate the full
// spatial tetrad once after convergence (also for arbitrary accelerated motion).
vec4 pmCurve(int m,float t,out vec4 U,out vec4 A){vec4 info=uProperRanges[m];float cycle,phase=pmPhase(m,t,cycle),u=(phase-info.z)/info.w;int n=int(info.y),j=clamp(int(floor(u)),0,n-2),row=int(info.x)+j;float x=clamp(u-float(j),0.,1.);if(uProperMeta[m].x<.5&&(u<=0.||u>=float(n-1))){row=int(info.x)+(u<=0.?0:n-1);U=pmTex(row,1);A=vec4(0.);return pmTex(row,0)+(t-info.z-float(row-int(info.x))*info.w)*U;}vec4 p=pmTex(row,1),q=pmTex(row+1,1),a=pmTex(row,5),b=pmTex(row+1,5);U=pmHerm(p,q,a,b,info.w,x);A=(6.*x*x-6.*x)*(p-q)/info.w+(3.*x*x-4.*x+1.)*a+(3.*x*x-2.*x)*b;return pmHerm(pmTex(row,0),pmTex(row+1,0),p,q,info.w,x)+cycle*uProperCycle[m];}
vec4 pmLocateSeed(int m,vec4 X,out PM P,float seed,bool near){vec4 info=uProperRanges[m];float t=near?seed:mouthLocalEvent(m,X).x;
 if(info.y>=2.&&uProperMeta[m].y<.5){
  if(!near){if(uProperMeta[m].x>.5)t=info.z+(X.x-pmTex(int(info.x),0).x)*(info.y-1.)*info.w/uProperCycle[m].x;
  for(int j=0;j<uProperLimits.x;j++){vec4 U,A,z=pmCurve(m,t,U,A);float dt=(z.x-X.x)/U.x;t-=dt;if(abs(dt)<2.e-5)break;}}
  for(int j=0;j<uProperLimits.x;j++){vec4 U,A,z=pmCurve(m,t,U,A),d=X-z;float residual=pmDot(U,d);if(abs(residual)<2.e-5)break;t-=clamp(residual/max(1.+pmDot(A,d),.1),-20.,20.);}
 }
 P=pmAt(m,t);return vec4(t,pmInverse(P,X-P.z).yzw);
}
vec4 pmLocate(int m,vec4 X,out PM P){return pmLocateSeed(m,X,P,0.,false);}
vec4 pmLocal(int m,vec4 X){PM P;return pmLocate(m,X,P);}
vec4 pmWorld(int m,vec4 X){PM P=pmAt(m,X.x);return P.z+P.F*vec4(0.,X.yzw);}
vec4 pmLocalFour(int m,vec4 k,float t){return pmInverse(pmAt(m,t),k);}
vec4 pmWorldFour(int m,vec4 k,float t){return pmAt(m,t).F*k;}
vec4 pmCoordinateK(PM P,vec3 y,vec4 K){vec4 k=pmInverse(P,K);k.x/=1.+dot(P.a,y);k.yzw-=cross(P.w,y)*k.x;return k;}
float pmTimeStep(int pair,float t,float kt){float h=FAR;if(abs(kt)<1.e-12)return h;for(int side=0;side<2;side++){int m=2*pair+side;vec4 r=uProperRanges[m];if(r.y<2.)continue;float end=r.z+(r.y-1.)*r.w,delta=0.;if(uProperMeta[m].x<.5){if(t<r.z){if(kt<0.)continue;delta=r.z-t;}else if(t>end){if(kt>0.)continue;delta=t-end;}}h=min(h,max(delta,4.*r.w)/abs(kt));}return h;}

