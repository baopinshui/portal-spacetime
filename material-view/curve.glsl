// Intersection state, populated AFTER an unchanged accepted geodesic step.
// A cubic Hermite interpolant uses its endpoints and coordinate tangents.
// Surface planes are intersected analytically; no ray reintegration/substeps.
bool matCurve=false;
float matLength=0.;
vec4 matStart,matEnd,matD0,matD1;
vec4 matC1,matC2,matC3;
vec4 matLow,matHigh;
void matBound(float u){
 vec4 a=u*matC1,b=u*u*matC2,c=u*u*u*matC3;
 vec4 p1=a/3.,p2=(2.*a+b)/3.,p3=a+b+c;
 matLow=min(vec4(0.),min(p1,min(p2,p3)));
 matHigh=max(vec4(0.),max(p1,max(p2,p3)));
}
void matPrepare(float timeScale){
 vec4 chord=(matEnd-matStart)/matLength;
 vec4 a=3.*chord-2.*matD0-matD1,b=matD0+matD1-2.*chord;
 matC1=vec4(matD0.yzw,matD0.x*timeScale)*matLength;
 matC2=vec4(a.yzw,a.x*timeScale)*matLength;
 matC3=vec4(b.yzw,b.x*timeScale)*matLength;
 matBound(1.);
}
vec4 matDerivative(float distance){float u=distance/matLength;return matD0+u*(2.*(3.*(matEnd-matStart)/matLength-2.*matD0-matD1)+3.*u*(matD0+matD1-2.*(matEnd-matStart)/matLength));}
float matCbrt(float x){return sign(x)*pow(abs(x),1./3.);}
int matPolish(vec4 p,inout vec3 roots,int count){
 // One algebraic residual correction, not a root-search loop. It removes the
 // cancellation in Cardano's two cube roots without resampling the geodesic.
 for(int i=0;i<3;i++){if(i>=count)break;float x=roots[i],f=p.x+x*(p.y+x*(p.z+x*p.w)),d=p.y+x*(2.*p.z+3.*x*p.w),d2=2.*p.z+6.*x*p.w,den=2.*d*d-f*d2;if(den!=0.)roots[i]-=2.*f*d/den;}
 return count;
}
int matRoots(vec4 p,out vec3 roots){
 roots=vec3(-2.);float scale=max(max(abs(p.x),abs(p.y)),max(abs(p.z),abs(p.w)));
 if(scale==0.)return 0;p/=scale;
 if(abs(p.w)<2.e-7){
  if(abs(p.z)<2.e-7){if(abs(p.y)<2.e-7)return 0;roots.x=-p.x/p.y;return 1;}
  float d=p.y*p.y-4.*p.z*p.x;if(d<0.)return 0;
  float q=-.5*(p.y+(p.y>=0.?1.:-1.)*sqrt(d));
  if(q==0.){roots.x=-p.y/(2.*p.z);return 1;}
  roots.xy=vec2(q/p.z,p.x/q);return 2;
 }
 vec3 c=p.xyz/p.w;float a=c.z/3.,P=c.y-3.*a*a,Q=2.*a*a*a-a*c.y+c.x,D=Q*Q/4.+P*P*P/27.;
 if(D>0.){float s=sqrt(D);roots.x=matCbrt(-Q/2.+s)+matCbrt(-Q/2.-s)-a;return matPolish(p,roots,1);}
 if(P>=0.){roots.x=-a;return 1;}
 float radius=2.*sqrt(-P/3.),angle=acos(clamp((3.*Q/(2.*P))*sqrt(-3./P),-1.,1.))/3.;
 roots=radius*cos(vec3(angle,angle-2.0943951023931953,angle-4.1887902047863905))-a;return matPolish(p,roots,3);
}
bool matSimplex(int part,vec4 X,vec4 A,vec4 e,vec4 f,vec4 g,float limit,out float hit,out vec4 weights,out vec3 normal){
 vec3 velocity=g.xyz/g.w,ep=e.xyz-velocity*e.w,fp=f.xyz-velocity*f.w,N=cross(ep,fp);
 float ee=dot(ep,ep),ff=dot(fp,fp),ef=dot(ep,fp),det=dot(N,N);if(!(det>1.e-30))return false;
 vec4 n=vec4(N,-dot(N,velocity)),poly=vec4(dot(n,X-A),dot(n,matC1),dot(n,matC2),dot(n,matC3));
 // Bernstein coefficients enclose every value on the accepted prefix.
 float uMax=min(1.,limit/matLength);
 vec3 coef=poly.yzw*vec3(uMax,uMax*uMax,uMax*uMax*uMax);
 vec4 control=poly.x+vec4(0.,coef.x/3.,(2.*coef.x+coef.y)/3.,dot(coef,vec3(1.)));
 float roundoff=2.e-6*(dot(abs(n),abs(X-A))+dot(abs(coef),vec3(1.)));
 if(all(greaterThan(control,vec4(roundoff)))||all(lessThan(control,vec4(-roundoff))))return false;
 vec3 roots;int count=matRoots(poly,roots);bool found=false;hit=limit;
 for(int i=0;i<3;i++){
  if(i>=count)break;float u=roots[i],distance=u*matLength;
  if(u<0.||u>1.||distance<1.e-6||distance>=hit)continue;
  vec4 point=X+u*(matC1+u*(matC2+u*matC3)),delta=point-A;vec3 r=delta.xyz-velocity*delta.w;
  float re=dot(r,ep),rf=dot(r,fp),alpha=(re*ff-rf*ef)/det,beta=(rf*ee-re*ef)/det,t=(delta.w-alpha*e.w-beta*f.w)/g.w;
  vec4 w=part==0?vec4(1.-alpha-beta,alpha,beta-t,t):part==1?vec4(1.-alpha,alpha-t,t-beta,beta):vec4(1.-t,t-alpha-beta,alpha,beta);
  if(any(lessThan(w,vec4(-2.e-5)))||any(greaterThan(w,vec4(1.00002))))continue;
  found=true;hit=distance;weights=w;
 }
 normal=N;return found;
}
