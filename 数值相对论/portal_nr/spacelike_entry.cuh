// In the flat exterior, the ray/torus quartic is depressed by shifting
// the origin to closest approach. Factor it with the largest cubic root.
DEV double maxroot(double a,double b,double c){
 double p=b-a*a/3.,q=c+a*(2.*a*a/27.-b/3.);
 double det=q*q*.25+p*p*p/27.;
 if(det>=0.){
    double u=cbrt(-.5*q-copysign(sqrt(det),q));
    return (u==0.?0.:u-p/(3.*u))-a/3.;
 }
 double e=sqrt(-p/3.);
 return 2.*e*cos(atan2(sqrt(-det),-.5*q)/3.)-a/3.;
}
DEV float enter(V P,V d,float radius){
 double X=P.x,Y=P.y,Z=P.z;
 double S=1./sqrt((double)d.x*d.x+(double)d.y*d.y+(double)d.z*d.z);
 double i=d.x*S,j=d.y*S,k=d.z*S,t0=-(X*i+Y*j+Z*k);
 X+=t0*i;Y+=t0*j;Z+=t0*k;
 double D=D0,A=D*D,H=(double)radius*radius,B=X*X+Y*Y+Z*Z-A-H;
 double p=2*B+4*A*k*k,q=8*A*k*Z,r=B*B+4*A*(Z*Z-H);
 double a=sqrt(fmax(0.,maxroot(2*p,p*p-4*r,-q*q)));
 double first=1.e7;
 if(a>1.e-12){
   double u=-.25*a*a-.5*p,v=.5*q/a;
   if(u+v>=0.)first=t0-.5*a-sqrt(u+v);
   if(u-v>=0.)first=fmin(first,t0+.5*a-sqrt(u-v));
 }else{
    double s=p*p*.25-r;
    if(s>=0.&&sqrt(s)>=p*.5)first=t0-sqrt(sqrt(s)-p*.5);
 }
 return (first>0. && first<1.e5)?float(first*S):1.e6f;
}
