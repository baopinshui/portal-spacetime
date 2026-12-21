// The velocity is supplied from the other patch. Advance the metric through
// the same time integrator, avoiding a jump in g / H when a new donor appears.
extern "C" __global__ void edge_step(double *u,int gn,const int *site,int count,
 double *history,double H,double a,double b,int publish) {
 int t=blockIdx.x*blockDim.x+threadIdx.x;
 int n=10*count;
 if(t>=n)return;
 int pos=(t/count)*gn+site[t%count];
 if(!publish){
   double k=H*u[pos+10*gn];
   if(a!=0.)k+=a*history[n+t];
   history[n+t]=k;
   history[t]=u[pos]+b*k;
 }else{
   history[2*n+t]=fabs(u[pos]-history[t]);
   u[pos]=history[t];
 }
}
// At a synchronized projection history[0:2] is free until the next RK step.
// Transfer the donor *increment*, preserving the metric integrated by edge_step.
extern "C" __global__ void edge_delta(double *u,int gn,const int *site,int count,
 double *history,int phase) {
 int t=blockIdx.x*blockDim.x+threadIdx.x;
 int n=10*count;
 if(t>=n)return;
 int pos=(t/count)*gn+site[t%count];
 if(phase<2)history[phase*n+t]=u[pos];
 else u[pos]=history[t]+(u[pos]-history[n+t]);
}
// Cell-centred Cartesian vacuum blocks. Only live interior sites have RK buffers.
extern "C" __global__ void exchange(double *dst,int nd,const int *to,
 const double *src,int ns,const int *from,int count){
 int t=blockIdx.x*blockDim.x+threadIdx.x;
 if(t>=20*count)return;
 int l=t/count,p=t%count;
 dst[l*nd+to[p]]=src[l*ns+from[p]];
}

extern "C" __global__ void transfer(double *dst,int nd,const int *to,
 const double *src,int ns,const int *from,int count,int X,int Y,int period,
 const double *w,const double *J,int transform,const double *metric,const int *adjacent) {
 // One thread evaluates a symmetric tensor and its time derivative. Transform
 // the perturbation relative to the analytic background, not the full metric.
 int p=blockIdx.x*blockDim.x+threadIdx.x;
 if(p>=count)return;
 // When g_00 < 0 every g^ii is positive on a spacelike slice. Test one
 // scalar before gathering a second normal neighbor. The actual direction
 // is selected from g^ii by the gravity operator. No velocity ghost is used.
 if(adjacent){
   const bool needed=metric[adjacent[p]]>=1.;
   dst[10*nd+to[p]]=needed?1.:0.;
   if(!needed)return;
 }
 int base=from[p];
 int z=period?base%period:0;
 const double *a=w+12*p;
 for(int field=0;field<(adjacent?10:20);field+=10){
   double v[10];
   #pragma unroll
   for(int l=0;l<10;l++)v[l]=0.;
   for(int i=0;i<4;i++)for(int j=0;j<4;j++)for(int k=0;k<4;k++){
     int m=base+X*i+Y*j+k-((period && z+k>=period)?period:0);
     double r=a[i]*a[j+4]*a[k+8];
     #pragma unroll
     for(int l=0;l<10;l++)v[l]+=r*src[(l+field)*ns+m];
   }
   if(transform){
     const double *b=J+p*9;
     double g[3][3]={{v[4],v[5],v[6]},{v[5],v[7],v[8]},{v[6],v[8],v[9]}};
     int m=4;
     #pragma unroll
     for(int i=0;i<3;i++){
       #pragma unroll
       for(int j=i;j<3;j++){
         double t=0.;
         #pragma unroll
         for(int k=0;k<3;k++){
           #pragma unroll
           for(int l=0;l<3;l++)t+=g[k][l]*b[3*k+i]*b[3*l+j];
         }
         v[m++]=t;
       }
     }
     double a1=v[1],a2=v[2],a3=v[3];
     #pragma unroll
     for(int i=0;i<3;i++)v[1+i]=b[i]*a1+b[3+i]*a2+b[6+i]*a3;
   }
   #pragma unroll
   for(int l=0;l<10;l++)dst[(field+l)*nd+to[p]]=v[l];
 }
}

extern "C" __global__ void update(double *u,int gn,const int *site,int count,
 double *a,double *mid,double H,double weight,int op,int *fail){
 int t=blockIdx.x*blockDim.x+threadIdx.x;
 if(t>=20*count)return;
 int pos=(t/count)*gn+site[t%count];
 double v=u[pos];
 if(op==0)mid[t]=.5*v+.125*a[t];
 if(op==2){mid[t]+=.5*v-.125*a[t];v=mid[t];}
 else if(op==3){u[pos]=mid[t];mid[t]=v;}
 else {v+=weight*a[t];u[pos]=v;}
 if(!isfinite(v))atomicCAS(fail,0,9);
}
