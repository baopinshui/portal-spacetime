// The whole a=0 rim has metric h^2 dn^2+(R-h*n.x)^2 dPhi^2.
// Cartesian sphere coordinates remove the 1/cos(s/h) stiffness everywhere,
// not just near a pole. J_phi is conserved exactly. The only remaining force
// is the physical azimuthal coupling; there is no polar connection to cancel.
vec3 pzN,pzP;float pzJ,pzPhi;bool pzReady=false;
void pzRHS(vec3 n,vec3 p,out vec3 dp,out float phi){
 float A=uParams.x-uParams.z*n.x,az=pzJ/A;
 dp=-dot(p,p)*n-(uParams.z*az*az/A)*(vec3(1.,0.,0.)-n.x*n);
 phi=uParams.z*az/A;
}
void pzBegin(vec3 q,vec3 v){
 float sigma=q.x/uParams.z,cs=cos(sigma),ss=sin(sigma);
 float cb=abs(q.y)==HALFPI?0.:cos(q.y),sb=sin(q.y);
 pzN=vec3(cs*cb,cs*sb,ss);
 pzP=v.x*vec3(-ss*cb,-ss*sb,cs)+v.y*vec3(-sb,cb,0.);
 pzJ=(uParams.x-uParams.z*pzN.x)*v.z;pzPhi=q.z;pzReady=true;
}
bool pzAdvance(inout vec3 q,inout vec3 v,out float distance,out float face){
 if(!pzReady)pzBegin(q,v);
 float A=uParams.x-uParams.z*pzN.x,force=uParams.z*pzJ/(A*A);
 float step=uStep*inversesqrt(1.+3.*force*force);
 vec3 n=pzN,p=pzP,a1,a2,a3,a4,n2,p2,n3,p3,n4,p4;float w1,w2,w3,w4;
 pzRHS(n,p,a1,w1);n2=n+.5*step*p;p2=p+.5*step*a1;
 pzRHS(n2,p2,a2,w2);n3=n+.5*step*p2;p3=p+.5*step*a2;
 pzRHS(n3,p3,a3,w3);n4=n+step*p3;p4=p+step*a3;
 pzRHS(n4,p4,a4,w4);
 vec3 N=n+step*(p+2.*p2+2.*p3+p4)/6.,P=p+step*(a1+2.*a2+2.*a3+a4)/6.;
 float phi=pzPhi+step*(w1+2.*w2+2.*w3+w4)/6.,fraction=1.;face=0.;
 if(N.x<0.){
   // Direct quadratic event interpolation through both endpoints and the
   // initial tangent. Evaluate the trajectory's cubic Hermite extension at
   // that root; never shorten and repeat an integration step.
   float linear=step*p.x,quad=N.x-n.x-linear;
   fraction=n.x==0.?0.:2.*n.x/(-linear+sqrt(linear*linear-4.*quad*n.x));
   float f=fraction,f2=f*f,f3=f2*f;vec3 endN=N;
   N=(2.*f3-3.*f2+1.)*n+(f3-2.*f2+f)*step*p+(-2.*f3+3.*f2)*N+(f3-f2)*step*P;
   P=(6.*f2-6.*f)*(n-endN)/step+(3.*f2-4.*f+1.)*p+(3.*f2-2.*f)*P;
   // Integrate the RK4 dense-output polynomial for azimuth.
   phi=pzPhi+step*((f-1.5*f2+2.*f3/3.)*w1+(f2-2.*f3/3.)*(w2+w3)+(-.5*f2+2.*f3/3.)*w4);
   N.x=0.;face=sign(N.y);
 }
 N=normalize(N);P-=N*dot(N,P);float az=pzJ/(uParams.x-uParams.z*N.x);
 pzN=N;pzP=P;pzPhi=phi;distance=step*fraction*uParams.z;
 if(face!=0.){
   if(abs(N.y)*uParams.z<=uSingEps)return false;
   float sigma=atan(N.z,abs(N.y));vec3 es=vec3(0.,-sin(sigma)*face,cos(sigma)),eb=vec3(-face,0.,0.);
   q=vec3(uParams.z*sigma,face*HALFPI,phi);v=vec3(dot(P,es),dot(P,eb),az);pzReady=false;
 }
 return true;
}
