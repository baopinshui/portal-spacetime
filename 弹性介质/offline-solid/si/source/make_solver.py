"""Generate an independent, cancellation-free SI version of the verified FEM.
The relativistic code and its saved runs are left unchanged.
"""
import pathlib
HERE=pathlib.Path(__file__).resolve().parent
src=(HERE.parent/'solver.cpp').read_text()
src=src.replace('// c=1, signature -+++.','// SI: seconds, metres, specific energies in J/kg; signature -+++.')
start=src.index('struct Metric ');end=src.index('struct Solid {')
physics=r'''
constexpr double EPS=1.0/(299792458.0*299792458.0);
// gradN stores c^2 grad(N); nu stores c^2(N^2-1), WITHOUT a subtraction.
struct Metric {double N,nu; V beta,gradN; M db;};
Metric metric(V q,bool flat=false,double speed=.4,double radius=3,double spin=.2,double eps=EPS){Metric g{};g.N=1;if(flat||q[2]<=-L)return g;
 double s=q[2],x=q[0],f=1,df=0,b=.3+s-L,bp=1,bpp=0,c2=0,dc2=0;
 if(s<L){double z=(s+L)/(2*L),S=sin(s/.12),C=cos(s/.12);f=z*z*z*(10+z*(-15+6*z));df=30*z*z*(1-z)*(1-z)/(2*L);b=.3-.12*C;bp=S;bpp=C/.12;c2=C*C;dc2=-2*C*S/.12;}
 double ac=radius>0?-speed*speed/(radius*(1-eps*speed*speed)):0,wc=radius>0?-speed/(radius*(1-eps*speed*speed)):-spin;
 double a=f*ac,ad=df*ac,w=f*wc,wd=df*wc,A=1+eps*a*x;
 g.nu=2*a*x+eps*a*a*x*x-w*w*x*x*c2;g.N=sqrt(1+eps*g.nu);g.beta={{w*b,0,-w*x*bp}};
 g.gradN={{(A*a-w*w*x*c2)/g.N,0,(A*ad*x-w*wd*x*x*c2-.5*w*w*x*x*dc2)/g.N}};
 g.db(0,2)=wd*b+w*bp;g.db(2,0)=-w*bp;g.db(2,2)=-x*(wd*bp+w*bpp);return g;
}
struct Material {double mu=.18,lambda=0,muv=.10,relax=.4;int law=1;double eps=EPS;};
struct Eval {M mass,P,Zdot,C; V momentum,drift,metricForce;double heatdot,energy,properRate,J,lagrangian,speed2;};
Eval evaluate(M F,M Fdot,V q,V v,M Z,double heat,Material par,bool flat,double speed=.4,double radius=3,double spin=.2){
 if(par.eps==0){
  Eval o{};Metric g=metric(q,flat,speed,radius,spin,0);M Ft=tr(F),Zi=inv(Z);double J=fabs(det(F)),Jz=sqrt(det(Z)),Je=J/Jz;
  M G=(F*Ft)*par.mu+(F*Zi*Ft)*(par.muv*Jz);double B=par.mu+par.muv/Jz,T=trace(G)/J,kap=.5*(B*J-T);
  o.C=Ft*F;o.J=J;o.properRate=1;V z=v+g.beta;o.speed2=dot(z,z);o.energy=heat+.5*(T+B*J-4*(par.mu+par.muv));
  o.lagrangian=-o.energy+.5*(dot(z,z)-g.nu);o.momentum=z;o.mass=ident();
  o.P=((F*par.mu+(F*Zi)*(par.muv*Jz))*(1/J)+tr(inv(F))*kap)*(-1);
  double hh=.5*(trace(o.C*Zi)-Je*Je);M A=o.C-Z*hh,ZA=Zi*A;o.Zdot=A*(1/par.relax);o.heatdot=par.muv/(2*Je*par.relax)*trace(ZA*ZA);
  o.metricForce=g.gradN*(-1)+tr(g.db)*z;o.drift=g.db*v;return o;
 }
 Eval o{};double eps=par.eps;Metric g=metric(q,flat,speed,radius,spin,eps);V z=v+g.beta;
 double r=g.nu-dot(z,z),l2=1+eps*r,l=sqrt(l2),D=fabs(det(F)),J=D*g.N/l,Jz=sqrt(det(Z)),Je=J/Jz;
 M Ft=tr(F),Zi=inv(Z),Bv=F*Zi*Ft,G0=(F*Ft)*par.mu+Bv*(par.muv*Jz),H=ident()+outer(z,z)*(eps/l2);
 double dust=1+eps*(heat-2*(par.mu+par.muv)),B=par.mu+par.muv/Jz,T=(trace(G0)+eps*dot(z,G0*z)/l2)/J,kap=.5*(B*J-T);
 o.C=Ft*H*F;o.J=J;o.properRate=l;o.speed2=dot(z,z)/(g.N*g.N);
 o.energy=heat+.5*(T+B*J-4*(par.mu+par.muv));
 // L + c^2. Rationalization retains O(1) kinetic/gravitational energy even
 // when both N and the proper-time factor round to exactly one.
 o.lagrangian=-o.energy*l-r/(l+1);
 M K0=ident()*trace(G0)-G0,K=K0*(1/(D*g.N));o.momentum=z*(dust/l)+(K*z)*eps;
 o.mass=(ident()*(1/l)+outer(z,z)*(eps/(l*l2)))*dust+K*eps;
 M KF=(F*par.mu+(F*Zi)*(par.muv*Jz))*(1/J);o.P=(H*KF+tr(inv(F))*kap)*(-l);
 double hh=.5*(trace(o.C*Zi)-Je*Je);M A=o.C-Z*hh;o.Zdot=A*(l/par.relax);M ZA=Zi*A;o.heatdot=par.muv*l/(2*Je*par.relax)*trace(ZA*ZA);
 double LN=-dust*g.N/l-.5*eps*(trace(G0)/D+eps*dot(z,K0*z)/(D*g.N*g.N)+B*D);
 o.metricForce=g.gradN*LN+tr(g.db)*o.momentum;
 V zd=g.db*v;double Nds=dot(g.gradN,v),lds=(g.N*Nds-dot(z,zd))/l,dlogD=trace(inv(F)*Fdot),dlogJz=.5*trace(Zi*o.Zdot);
 M Gd=(Fdot*Ft+F*tr(Fdot))*par.mu+(Fdot*Zi*Ft+F*Zi*tr(Fdot)-F*Zi*o.Zdot*Zi*Ft+Bv*dlogJz)*(par.muv*Jz);
 M Kd=(ident()*trace(Gd)-Gd)*(1/(D*g.N))-K*(dlogD+eps*Nds/g.N);
 o.drift=z*(eps*(o.heatdot/l-dust*lds/l2))+zd*(dust/l)+(Kd*z+K*zd)*eps;return o;
}
'''
src=src[:start]+physics+src[end:]
src=src.replace('1/sqrt(1-speed*speed)','1/sqrt(1-par.eps*speed*speed)').replace('sqrt(1-bodySpeed*bodySpeed)','sqrt(1-par.eps*bodySpeed*bodySpeed)')
src=src.replace('r.speed2<.995','par.eps*r.speed2<.995')
src=src[:src.index('API void solid_metric(')]+r'''
API void solid_light_speed(void* p,double c){((Solid*)p)->par.eps=c>0?1/(c*c):0;}
API void solid_eval_si(const double* x,double* out,double eps){M F=mat(x),Fd=mat(x+9),Z=mat(x+24);V q=vec(x+18),v=vec(x+21);Eval e=evaluate(F,Fd,q,v,Z,x[33],Material{.18,0,.10,.4,1,eps},false);std::memcpy(out,e.momentum.x,24);std::memcpy(out+3,e.mass.x,72);std::memcpy(out+12,e.P.x,72);std::memcpy(out+21,e.metricForce.x,24);std::memcpy(out+24,e.drift.x,24);std::memcpy(out+27,e.Zdot.x,72);out[36]=e.heatdot;out[37]=e.lagrangian;}
'''
(HERE/'solver.cpp').write_text(src)
(HERE/'build.cmd').write_text((HERE.parent/'build.cmd').read_text().replace('/Fe:solid.dll','/Fe:solid_si2.dll'))
