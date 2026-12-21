#define HD __device__ __forceinline__
// core.h is prepended by backend.py after the HD definition.
extern "C" {
__global__ void lengths(const double* q,const int* edge,const int* alive,double* length,double* grad,int ne,Geo g,int* bad){
 int e=blockDim.x*blockIdx.x+threadIdx.x;if(e>=ne)return;
 if(!alive[e]){length[e]=0;for(int k=0;k<8;k++)grad[8*e+k]=0;return;}
 D d=intrinsic_edge(read4(q+4*edge[2*e]),read4(q+4*edge[2*e+1]),g);
 length[e]=d.v;for(int k=0;k<8;k++)grad[8*e+k]=d.d[k];
 if(!(d.v>0&&isfinite(d.v)))atomicOr(bad,1);
}
__global__ void elements(const double* q,const int* tets,const double* len,const int* te,const double* inv,const double* vol,const double* ell,double* state,double* ef,double* diag,int* alive,int nt,Geo geo,Material mat,double dt,int update,int* bad){
 int t=blockDim.x*blockIdx.x+threadIdx.x;if(t>=nt)return;double* st=state+NS*t;
 if(st[10]>=1){for(int j=0;j<6;j++)ef[6*t+j]=0;for(int j=0;j<5;j++)diag[5*t+j]=0;return;}
 V x0=read4(q+4*tets[4*t]),x1=read4(q+4*tets[4*t+1]),x2=read4(q+4*tets[4*t+2]),x3=read4(q+4*tets[4*t+3]);
 V center=project((x0+x1+x2+x3)*.25,geo),normal=surface(center,V{},geo).normal;
 if(!(oriented_volume6(x1-x0,x2-x0,x3-x0,normal)>0)){atomicOr(bad,16);return;}
 double ll[6];for(int j=0;j<6;j++)ll[j]=len[te[6*t+j]];
 M A=read9(inv+9*t),C=mul(mul(trans(A),edge_gram(ll)),A);
 Response r=constitutive(C,st,mat,ell[t],dt,update!=0);
 if(!r.valid){atomicOr(bad,2);return;}
 M S=scale(mul(mul(A,r.dWdC),trans(A)),vol[t]);edge_derivatives(S,ll,ef+6*t);
 diag[5*t]=r.energy*vol[t];diag[5*t+1]=r.stretch;diag[5*t+2]=r.vm;diag[5*t+3]=r.pressure;diag[5*t+4]=r.J;
 if(st[10]<1)for(int j=0;j<6;j++)atomicAdd(alive+te[6*t+j],1);
}
__global__ void gather_edges(const int* ptr,const int* ids,const double* ef,double* sum,int ne){
 int e=blockDim.x*blockIdx.x+threadIdx.x;if(e>=ne)return;double f=0;for(int i=ptr[e];i<ptr[e+1];i++)f+=ef[ids[i]];sum[e]=f;
}
__global__ void gather_nodes(const int* ptr,const int* ids,const double* grad,const double* sum,double* force,int nn){
 int n=blockDim.x*blockIdx.x+threadIdx.x;if(n>=nn)return;V f{};
 for(int j=ptr[n];j<ptr[n+1];j++){int k=ids[j],e=k/2,side=k%2;for(int a=0;a<4;a++)f[a]-=sum[e]*grad[8*e+4*side+a];}
 write4(force+4*n,f);
}
__global__ void move(double* q,double* v,const double* f,const double* mass,int nn,double dt,Geo g,int* bad){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;
 V x=read4(q+4*i),vel=read4(v+4*i);vel=vel+tangent(x,read4(f+4*i),g)*(dt/(2*mass[i]));
 drift(x,vel,dt,g);write4(q+4*i,x);write4(v+4*i,vel);
 Surface sf=surface(x,vel,g);
 if(!(fabs(sf.residual)<1e-10&&isfinite(dot(vel,vel))))atomicOr(bad,4);
}
__global__ void kick(double* v,const double* q,const double* f,const double* mass,int nn,double dt,Geo g){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;V x=read4(q+4*i),vel=read4(v+4*i);
 vel=vel+tangent(x,read4(f+4*i),g)*(dt/(2*mass[i]));write4(v+4*i,vel);
}
__device__ unsigned hash4(int x,int y,int z,int w,unsigned mask){return (unsigned(x)*73856093u^unsigned(y)*19349663u^unsigned(z)*83492791u^unsigned(w)*2654435761u)&mask;}
__global__ void build_hash(const double* q,int* head,int* next,int* cell,int nn,double diameter,unsigned mask){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;int c[4];for(int j=0;j<4;j++){c[j]=int(floor(q[4*i+j]/diameter));cell[4*i+j]=c[j];}
 unsigned h=hash4(c[0],c[1],c[2],c[3],mask);next[i]=atomicExch(head+h,i);
}
__global__ void contact(const double* q,const int* head,const int* next,const int* cell,double* force,double* energy,int nn,double diameter,double stiffness,unsigned mask,int* bad){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;V x=read4(q+4*i),f{};double E=0;const int* cc=cell+4*i;
 for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++)for(int d=-1;d<=1;d++){
  int cx=cc[0]+a,cy=cc[1]+b,cz=cc[2]+c,cw=cc[3]+d;unsigned h=hash4(cx,cy,cz,cw,mask);
  for(int j=head[h];j>=0;j=next[j]){
   if(j==i||cell[4*j]!=cx||cell[4*j+1]!=cy||cell[4*j+2]!=cz||cell[4*j+3]!=cw)continue;
   V delta=x-read4(q+4*j);double l2=dot(delta,delta);if(l2>=diameter*diameter)continue;
   // Same conservative repulsion before/after fracture: no contact-energy jump at deletion.
   if(l2==0){atomicOr(bad,8);continue;}
   double l=sqrt(l2),gap=diameter-l;f=f+delta*(stiffness*gap/l);E+=.25*stiffness*gap*gap;
  }
 }write4(force+4*i,read4(force+4*i)+f);energy[i]=E;
}
// Exact candidate list in the same 4D distance used by the contact potential.
// Count and fill traverse the same immutable hash; dense clusters have no cap.
__global__ void contact_candidates(const double* q,const int* head,const int* next,const int* cell,
 int* count,const long long* offsets,int* ids,int nn,double radius,unsigned mask,int fill){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;
 V x=read4(q+4*i);const int* cc=cell+4*i;int found=0;
 for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++)for(int d=-1;d<=1;d++){
  int cx=cc[0]+a,cy=cc[1]+b,cz=cc[2]+c,cw=cc[3]+d;
  for(int j=head[hash4(cx,cy,cz,cw,mask)];j>=0;j=next[j]){
   if(j==i||cell[4*j]!=cx||cell[4*j+1]!=cy||cell[4*j+2]!=cz||cell[4*j+3]!=cw)continue;
   V delta=x-read4(q+4*j);
   if(dot(delta,delta)<=radius*radius){if(fill)ids[offsets[i]+found]=j;found++;}
  }
 }
 if(!fill)count[i]=found;
}
__global__ void listed_contact(const double* q,const long long* offsets,const int* ids,
 double* force,double* energy,int nn,double diameter,double stiffness,int* bad){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;
 V x=read4(q+4*i),f{};double E=0;
 for(long long k=offsets[i];k<offsets[i+1];k++){
  V delta=x-read4(q+4*ids[k]);double l2=dot(delta,delta);
  if(l2>=diameter*diameter)continue;
  if(l2==0){atomicOr(bad,8);continue;}
  double l=sqrt(l2),gap=diameter-l;f=f+delta*(stiffness*gap/l);E+=.25*stiffness*gap*gap;
 }
 write4(force+4*i,read4(force+4*i)+f);energy[i]=E;
}
__global__ void audit(const double* q,const double* v,const double* mass,double* out,int nn,Geo g){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;V x=read4(q+4*i),vel=read4(v+4*i);Surface s=surface(x,vel,g);
 out[5*i]=.5*mass[i]*dot(vel,vel);out[5*i+1]=fabs(s.residual);out[5*i+2]=fabs(dot(s.normal,vel));out[5*i+3]=sqrt(dot(vel,vel));
 out[5*i+4]=mass[i]*(x[0]*vel[1]-x[1]*vel[0]);
}
}
