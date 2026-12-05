struct SteelResponse {M S;double stored,potential,vm,J,stretch;int valid;};
// State 0:9 = inverse plastic deformation gradient, NOT additive plastic strain.
// 9 alpha; 10 D; 11 onset marker; 12 reserved; 13 plastic dissipation; 14 fracture dissipation.
HD SteelResponse steel_trial(M C,const double* old,double* next,Material p,double ell,bool damage){
 SteelResponse o{};for(int i=0;i<15;i++)next[i]=old[i];
 if(old[10]>=1){o.valid=1;return o;}
 M Ki=read9(old),Ce=mul(mul(trans(Ki),C),Ki),U;double lam[3];eigen(Ce,U,lam);
 if(!(lam[0]>0&&lam[1]>0&&lam[2]>0))return o;
 double e[3],tr=0,dev2=0;for(int i=0;i<3;i++){e[i]=.5*log(lam[i]);tr+=e[i];}
 for(int i=0;i<3;i++){e[i]-=tr/3;dev2+=e[i]*e[i];}
 double q=sqrt(6*p.mu*p.mu*dev2),Y=p.yield+p.hardening*old[9];
 double da=q>Y?(q-Y)/(3*p.mu+p.hardening):0,alpha=old[9]+da;
 double ratio=da>0?3*p.mu*da/q:0,elastic=.5*p.bulk*tr*tr;
 M plastic=eye(),stress{};
 for(int i=0;i<3;i++){
  double er=(1-ratio)*e[i];elastic+=p.mu*er*er;
  plastic(i,i)=exp(-ratio*e[i]);stress(i,i)=.5*(p.bulk*tr+2*p.mu*er)/lam[i];
 }
 M Kin=da>0?mul(Ki,mul(mul(U,plastic),trans(U))):Ki;
 if(!(det3(Kin)>0&&isfinite(det3(Kin))))return o;
 double stored=elastic+.5*p.hardening*alpha*alpha,D=old[10];
 if(damage&&alpha>=p.onset){
  double wf=2*p.Gf/(p.yield+p.hardening*p.onset);
  // Linear EFFECTIVE traction versus equivalent plastic opening, including
  // hardening. Gf specifies post-initiation softening work, not independently
  // calibrated fracture-surface energy or a triaxiality-dependent ductile law.
  double opening=ell*(alpha-p.onset),sigma0=p.yield+p.hardening*p.onset;
  double target=opening>=wf?1:1-sigma0*(1-opening/wf)/(p.yield+p.hardening*alpha);
  D=fmax(D,target);next[11]=p.onset;
 }
 write9(next,Kin);next[9]=alpha;next[10]=D;
 next[13]=old[13]+(1-old[10])*p.yield*da;
 next[14]=old[14]+(D-old[10])*stored;
 o.S=scale(mul(mul(Ki,mul(mul(U,stress),trans(U))),trans(Ki)),1-D);
 o.stored=(1-D)*stored;
 // This potential is variational for fixed old damage, before the staggered damage update.
 o.potential=(1-old[10])*(stored+p.yield*da);
 o.vm=(1-D)*q*(1-ratio);o.J=sqrt(lam[0]*lam[1]*lam[2]);
 o.stretch=sqrt(fmax(lam[0],fmax(lam[1],lam[2])));o.valid=isfinite(o.stored);return o;
}
