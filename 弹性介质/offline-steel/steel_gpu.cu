HD M inverse3(M a){
 M r{};double d=det3(a);
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)r(i,j)=(a((j+1)%3,(i+1)%3)*a((j+2)%3,(i+2)%3)-a((j+1)%3,(i+2)%3)*a((j+2)%3,(i+1)%3))/d;
 return r;
}
// Exterior Cartesian atlas: d is the unfolded distance from the filled
// disk. It agrees exactly with ordinary XYZ outside the entrance. A positive
// rational continuation gives a nonsingular chart through the throat.
HD fem::J unfolded(fem::J s,Geo g,double padding){
 using namespace fem;double h=g.a/2,origin=PI*g.h/2-h-padding;
 if(s.v>=origin)return s+J(h-origin);
 J t=(J(origin)-s)/J(h);return J(h)*(J(1)+t)/(J(1)+J(2)*t+J(2)*t*t);
}
HD void exterior_frame(double* xyz,Geo g,double padding,M& H,M* derivatives){
 using namespace fem;J x=var(xyz[0],0),y=var(xyz[1],1),z=var(xyz[2],2);
 double radius0=hypot(x.v,y.v);J r=radius0?root(x*x+y*y):J(0);
 bool rim=radius0>g.R;J u=rim?r-J(g.R):J(0);
 J d=rim?root(u*u+z*z):absolute(z);
 H=eye();if((padding==0&&d.v>=g.a)||(!rim&&d.v>=g.a/2))return;
 double cutoff=g.a/2,origin=PI*g.h/2-cutoff-padding;
 J s=d+J(origin-cutoff),sp(1);
 if(d.v<cutoff){
  J v=d/J(cutoff),a=J(2)*v-J(1),disc=root(a*a+J(8)*v*(J(1)-v));
  J t=v.v>.5?J(2)*(J(1)-v)/(a+disc):(disc-a)/(J(4)*v);
  J den=J(1)+J(2)*t+J(2)*t*t;
  s=J(origin)-J(cutoff)*t;sp=den*den/(J(1)+J(4)*t+J(2)*t*t);
 }
 J b=radius(s,g),bp=prime(s,g),nr[2]={r.v?x/r:J(1),r.v?y/r:J(0)},h[3][3]{};
 if(rim){
  J ed[3]={nr[0]*u/d,nr[1]*u/d,z/d},et[3]={J(0)-nr[0]*z/d,J(0)-nr[1]*z/d,u/d},az[3]={J(0)-nr[1],nr[0],J(0)};
  // tan(chart angle) = lambda * tan(physical angle). This preserves
  // Cartesian radial distance exactly on the adjacent flat disk.
  J lambda=d/b,den=root(lambda*lambda*u*u+z*z),co=lambda*u/den,si=z/den;
  J k=(J(g.R)+b*co)/r,scale=d*d/(den*den),cross=J(0)-co*si*(J(1)-lambda*bp*sp)/lambda;
  for(int i=0;i<3;i++)for(int j=0;j<3;j++)h[i][j]=sp*ed[i]*ed[j]+et[i]*(scale*et[j]+cross*ed[j])+k*az[i]*az[j];
 }else{
  h[0][0]=h[1][1]=J(1);h[2][2]=sp;
 }
 for(int i=0;i<3;i++)for(int j=0;j<3;j++){H(i,j)=h[i][j].v;for(int k=0;k<3;k++)derivatives[k](i,j)=h[i][j].d[k];}
}
extern "C" __global__ void steel_chart(int n,const double* q,double* chi,double* jac,Geo g,double padding,int* bad){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;
 fem::J x[4],y[3];for(int k=0;k<4;k++)x[k]=fem::var(q[4*i+k],k);
 {
  using namespace fem;J r2=x[0]*x[0]+x[1]*x[1],r=r2.v?root(r2):J(0);
  bool rim=r.v>g.R;J u=rim?r-J(g.R):J(0),b=rim?root(u*u+x[2]*x[2]):absolute(x[2]);
  if(padding==0&&b.v>=g.a&&x[3].v>0){for(int j=0;j<3;j++)y[j]=x[j];}
  else{
   if(!(b.v>0)){atomicOr(bad,4);return;}
   J s=b.v<g.a?J(g.h)*angle(x[3],J(g.a)-b):J(x[3].v>=0?1:-1)*(J(PI*g.h/2)+b-J(g.a));
   J d=unfolded(s,g,padding),lambda=d/b;
   if(rim){
    J den=root(u*u+lambda*lambda*x[2]*x[2]),scale=(J(g.R)+d*u/den)/r;
    y[0]=x[0]*scale;y[1]=x[1]*scale;y[2]=d*lambda*x[2]/den;
   }else{y[0]=x[0];y[1]=x[1];y[2]=x[2].v>0?d:J(0)-d;}
  }
 }
 for(int j=0;j<3;j++){chi[3*i+j]=y[j].v;for(int k=0;k<4;k++)jac[12*i+4*j+k]=y[j].d[k];}
}
extern "C" __global__ void steel_project(int n,const double* input,double* q,double* norm,Geo g,int* bad){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;
 V x=project(read4(input+4*i),g);Surface sf=surface(x,V{},g);
 if(!(fabs(sf.residual)<1e-9 && isfinite(dot(sf.normal,sf.normal))))atomicOr(bad,4);
 write4(q+4*i,x);write4(norm+4*i,sf.normal);
}
// A convex tet inside the disk, or wholly outside its radius-a tube,
// has constant Cartesian coframe. The box test is only a sufficient test.
HD bool cartesian_cell(double x[4][3],double padding,Geo g){
 double lower[3];
 for(int j=0;j<3;j++){
  double lo=x[0][j],hi=lo;
  for(int l=1;l<4;l++){lo=fmin(lo,x[l][j]);hi=fmax(hi,x[l][j]);}
  lower[j]=fmax(0.,fmax(lo,-hi));
 }
 if(padding==0&&hypot(fmax(hypot(lower[0],lower[1])-g.R,0.),lower[2])>=g.a)return true;
 if(lower[2]<g.a/2)return false;
 for(int l=0;l<4;l++)if(hypot(x[l][0],x[l][1])>g.R)return false;
 return true;
}
extern "C" __global__ void steel_forces(int nt,const int* tet,const double* chi,
 double* ref,double* weight,double* ell,double* mass,const double* state,double* next,double* forces,
 double* diag,unsigned char* flat_ref,const unsigned char* uniform_state,unsigned char* next_uniform,
 Geo g,Material p,double padding,int init,int commit,int* bad){
 int t=blockIdx.x*blockDim.x+threadIdx.x;if(t>=nt)return;
 int id[4];double x[4][3],force[4][3]={};M grad{};
 for(int a=0;a<4;a++){id[a]=tet[4*t+a];for(int j=0;j<3;j++)x[a][j]=chi[3*id[a]+j];}
 bool cartesian=cartesian_cell(x,padding,g);
 if(init)flat_ref[t]=cartesian;
 bool group=cartesian&&flat_ref[t]&&uniform_state[t];
 if(commit)next_uniform[t]=group;
 int copies=group&&!init?4:1;
 for(int j=0;j<3;j++)for(int k=0;k<3;k++)grad(j,k)=x[k+1][j]-x[0][j];
 double stats[9]={0,0,0,0,1e100,0,0,0,1}; // energy,stretch,vm,alpha,minJ,Qp,Qd,mean D,min D
 for(int a=0;a<4;a+=copies){
  int gp=t*4+a;double s=0,e=0,z=0,N[4];
  for(int l=0;l<4;l++){N[l]=l==a?.5854101966249685:.1381966011250105;s+=N[l]*x[l][0];e+=N[l]*x[l][1];z+=N[l]*x[l][2];}
  M H{},derivative[3]{};double coord[3]={s,e,z};
  if(cartesian)H=eye();else exterior_frame(coord,g,padding,H,derivative);
  if(!(det3(H)>0)){atomicOr(bad,4);return;}
  if(init){
   M physical=mul(H,grad);double determinant=det3(physical);if(!(fabs(determinant)>0)){atomicOr(bad,16);return;}
   M G=inverse3(physical);
   write9(ref+9*gp,G);weight[gp]=fabs(determinant)/24.;
   double greatest=0;
   for(int l=0;l<4;l++){double squared=0;for(int j=0;j<3;j++){double v=l?G(l-1,j):-(G(0,j)+G(1,j)+G(2,j));squared+=v*v;}greatest=fmax(greatest,squared);atomicAdd(mass+id[l],p.rho*weight[gp]*N[l]);}
   ell[gp]=1/sqrt(greatest);
  }
  const double* old=state+15*gp;double trial[15];double w=weight[gp]*copies;
  if(old[10]>=1){stats[5]+=old[13]*w;stats[6]+=old[14]*w;stats[7]+=.25*copies;stats[3]=fmax(stats[3],old[9]);if(commit)for(int l=0;l<copies;l++)for(int i=0;i<15;i++)next[15*(gp+l)+i]=old[i];continue;}
  M G=read9(ref+9*gp),L=mul(grad,G),F=mul(H,L);
  if(!(det3(F)>0)){atomicOr(bad,16);return;}
  SteelResponse r=steel_trial(mul(trans(F),F),old,trial,p,ell[gp],true);
  if(!r.valid){atomicOr(bad,2);return;}
  if(commit)for(int l=0;l<copies;l++)for(int i=0;i<15;i++)next[15*(gp+l)+i]=trial[i];
  M P=scale(mul(F,r.S),2*w),B=mul(mul(trans(H),P),trans(G)),T=mul(P,trans(L));
  double work[3]={};
  for(int j=0;j<9;j++){for(int k=0;k<3;k++)work[k]+=T.a[j]*derivative[k].a[j];}
  for(int l=0;l<4;l++)for(int j=0;j<3;j++)
   force[l][j]-=(l?B(j,l-1):-(B(j,0)+B(j,1)+B(j,2)))+N[l]*work[j];
  stats[0]+=r.stored*w;stats[1]=fmax(stats[1],r.stretch);stats[2]=fmax(stats[2],r.vm);stats[3]=fmax(stats[3],trial[9]);
  stats[4]=fmin(stats[4],r.J);stats[5]+=trial[13]*w;stats[6]+=trial[14]*w;stats[7]+=.25*copies*trial[10];stats[8]=fmin(stats[8],trial[10]);
 }
 for(int l=0;l<4;l++)for(int j=0;j<3;j++)atomicAdd(forces+3*id[l]+j,force[l][j]);
 if(commit||init)for(int j=0;j<9;j++)diag[9*t+j]=stats[j];
}
extern "C" __global__ void steel_nodal(int n,const double* f,const double* jac,double* out){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;
 for(int k=0;k<4;k++){double v=0;for(int j=0;j<3;j++)v+=f[3*i+j]*jac[12*i+4*j+k];out[4*i+k]=v;}
}

// Update only the preconditioner with the directional J2 loading tangent.
// The endpoint residual always uses the full constitutive law and metric.
extern "C" __global__ void steel_soft_rows(int count,const long long* active,const int* tets,
 const double* inverse,const double* old,const double* trial,int nf,int nc,int scale_cells,
 double dx,double kappa,Material p,float* rows,int* touched){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=count)return;
 int t=(int)active[i];double delta[6][6]={};
 for(int point=0;point<4;point++){
  const double* o=old+15*(4*t+point);const double* v=trial+15*(4*t+point);
  double da=v[9]-o[9],D=v[10];if(da<=1e-12&&D==0)continue;
  double shear=p.mu*(1-D),rank=0;double dir[6]={};
  if(da>1e-12&&D<1){
   // K_old^-1 K_trial is the symmetric exponential plastic increment.
   // Its deviator gives the corotated flow direction to first order in da.
   M inc=mul(inverse3(read9(o)),read9(v));double tr=trace(inc)/3;
   for(int j=0;j<3;j++)inc(j,j)-=tr;
   double n=sqrt(norm2(inc));
   if(n>0){
    dir[0]=inc(0,0)/n;dir[1]=inc(1,1)/n;dir[2]=inc(2,2)/n;
    dir[3]=.5*(inc(0,1)+inc(1,0))/n;dir[4]=.5*(inc(1,2)+inc(2,1))/n;dir[5]=.5*(inc(2,0)+inc(0,2))/n;
    double flow=p.yield+p.hardening*v[9],ratio=flow/(flow+3*p.mu*da);
    rank=-2*shear*(ratio-p.hardening/(p.hardening+3*p.mu));shear*=ratio;
   }
  }
  double dm=shear-p.mu,dl=-p.bulk*D-2*dm/3;
  for(int a=0;a<6;a++)for(int b=0;b<6;b++)
   delta[a][b]+=.25*((a<3&&b<3?dl:0)+(a==b?(a<3?2:1)*dm:0)+rank*dir[a]*dir[b]);
 }
 int origin[3],at[4][3],id[4];double grad[4][3]={};
 for(int a=0;a<4;a++){
  int v=tets[4*t+a];int pos[3]={v/(nf*nf),v/nf%nf,v%nf};
  for(int j=0;j<3;j++){
   if(a==0)origin[j]=pos[j];at[a][j]=origin[j]/scale_cells+pos[j]-origin[j];
   if(a){grad[a][j]=inverse[9*t+3*(a-1)+j]/scale_cells;grad[0][j]-=grad[a][j];}
  }
  id[a]=(at[a][0]*nc+at[a][1])*nc+at[a][2];
 }
 const int component[3][3]={{0,3,5},{3,1,4},{5,4,2}};
 double factor=kappa*dx*dx*dx/6;
 for(int a=0;a<4;a++){
  atomicExch(touched+id[a],1);
  for(int b=0;b<4;b++){
   int off=13+9*(at[b][0]-at[a][0])+3*(at[b][1]-at[a][1])+at[b][2]-at[a][2];
   for(int u=0;u<3;u++)for(int v=0;v<3;v++){
    double entry=0;
    for(int j=0;j<3;j++)for(int k=0;k<3;k++)entry+=grad[a][j]*delta[component[u][j]][component[v][k]]*grad[b][k];
    atomicAdd(rows+(id[a]*27+off)*9+u*3+v,(float)(factor*entry));
   }
  }
 }
}
// Frequency bound for approaching penalty contacts. Use relative motion so a
// rigid translation never forces a shorter step. Computed on accepted states.
extern "C" __global__ void steel_contact_rate(int nn,const double* q,const double* v,const double* acc,
 const double* mass,const long long* offsets,const int* ids,double dt,double diameter,double stiffness,double* rates){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=nn)return;
 V x=read4(q+4*i),vel=read4(v+4*i),a=read4(acc+4*i);
 double rate2=0;
 for(long long k=offsets[i];k<offsets[i+1];k++){
  int j=ids[k];V delta=x-read4(q+4*j),dv=vel-read4(v+4*j),da=a-read4(acc+4*j);
  double distance=sqrt(dot(delta,delta));
  double travel=2*dt*(sqrt(dot(dv,dv))+.5*dt*sqrt(dot(da,da)));
  if(distance-diameter<=travel)rate2+=stiffness*(1/mass[i]+1/mass[j]);
 }
 rates[i]=sqrt(rate2);
}
