// x-s P1 triangles, per metre of initial thickness. The unused y direction
// has unit stretch relative to the local transported natural material.
// Each graph launch alternates two buffers. Only accepted endpoints advance
// control[0]. control[1] latches the rear event, a failed step or a frame.
extern "C" __global__ void planarClock(const double4* q,const double4* p,const double4* acc,
        const double* old,double* g,double nominal,double* rates,int* control){
    if(control[1])return;
    __shared__ double h;
    if(!threadIdx.x){
        // Rate is the root of the sum of squared frequencies of current
        // and nearby contacts at the most constrained node.
        double near2=rates[0];
        h=near2>0.?fmin(nominal,.44/sqrt(near2)):nominal;
        h=fmin(h,rates[3]-old[5]);
        rates[0]=0.;rates[1]=0.;
    }
    __syncthreads();
    gateClock(q,p,acc,old,g,h,control+1);
    if(!threadIdx.x)g[11]=old[11];
}

extern "C" __global__ void planarElements(const double4* q,const int4* tri,
        const double* old,double* state,double2* forces,double* diag,Material mat,int* bad){
    int e=blockDim.x*blockIdx.x+threadIdx.x;
    if(e>=ne||*bad)return;
    const double* st=old+NS*e;double* out=state+NS*e;
    double* d=diag+5*e;double2* f=forces+3*e;
    if(st[10]>=1.){
        for(int k=0;k<NS;k++)out[k]=st[k];
        f[0]=f[1]=f[2]=make_double2(0.,0.);
        d[0]=d[1]=d[3]=0.;d[2]=1.;d[4]=st[9];return;
    }
    int4 t=tri[e];
    double4 a=q[t.x],b=q[t.y],c=q[t.z];
    // The two legs follow signed x and s reference axes; both halves
    // of a cell and both diagonal orientations use the same formula.
    double unit=(a.w+b.w+c.w)/3.;
    double gx=(t.w&1?-1.:1.)/(dx*unit),gz=(t.w&2?-1.:1.)/(dx*unit);
    double xx=(b.x-a.x)*gx,zx=(b.z-a.z)*gx;
    double xz=(c.x-a.x)*gz,zz=(c.z-a.z)*gz;
    double J=xx*zz-xz*zx;
    if(!(J>0.&&isfinite(J))){atomicOr(bad,4);return;}
    M C=eye();
    C(0,0)=xx*xx+zx*zx; C(2,2)=xz*xz+zz*zz; C(0,2)=C(2,0)=xx*xz+zx*zz;
    SteelResponse res=steel_trial(C,st,out,mat,ell,true);
    if(!res.valid||!isfinite(res.stored+res.vm+out[10]+out[13]+out[14]+norm2(res.S))){
        atomicOr(bad,8);return;
    }
    // f = -2 area_0 F (dPsi/dC) grad(N)/b
    double xxS=res.S(0,0),xzS=res.S(0,2),zzS=res.S(2,2);
    double2 fb=make_double2(-dx*dx*gx*(xx*xxS+xz*xzS),-dx*dx*gx*(zx*xxS+zz*xzS));
    double2 fc=make_double2(-dx*dx*gz*(xx*xzS+xz*zzS),-dx*dx*gz*(zx*xzS+zz*zzS));
    f[0]=make_double2(-fb.x-fc.x,-fb.y-fc.y);f[1]=fb;f[2]=fc;
    d[0]=J;d[1]=res.vm;d[2]=out[10];d[3]=res.stored;d[4]=out[9];
}

HD void maxPositive(double* addr,double v){
    if(v>0.)atomicMax((unsigned long long*)addr,__double_as_longlong(v));
}
extern "C" __global__ void planarFinish(const double4* q,double4* p,double4* acc,
        const int* off,const int* inc,const double2* forces,const double* im,Material mat,
        const double* g,const int* head,const int* next,int mask,double* rates,int* bad){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    if(i>=nodes||*bad)return;
    double4 f=make_double4(0.,0.,0.,0.);
    for(int k=off[i];k<off[i+1];k++){
        double2 a=forces[inc[k]];f.x+=a.x;f.z+=a.y;
    }
    double4 x=q[i];
    int cx=int(floor(x.x/cellsize)),cz=int(floor(x.z/cellsize));
    double kc=.25*(mat.bulk+4./3.*mat.mu),near2=0.,real2=0.;
    // cellsize covers the largest diameter plus the look-ahead distance.
    // Count each physical neighbour once, including after disconnection.
    for(int a=cx-1;a<=cx+1;a++)for(int c=cz-1;c<=cz+1;c++){
        for(int j=head[bucket(a,0,c,mask)];j>=0;j=next[j]){
            if(j==i)continue;
            double4 y=q[j];double u=.5*(x.w+y.w),d=.8*dx*u;
            double X=x.x-y.x,Z=x.z-y.z,l2=X*X+Z*Z,reach=d+.10*dx;
            if(l2>=reach*reach)continue;
            if(int(floor(y.x/cellsize))!=a||int(floor(y.z/cellsize))!=c)continue;
            double k=kc/(u*u),rate=k*(im[i]+im[j]);near2+=rate;
            if(l2>=d*d)continue;
            if(l2==0.){atomicOr(bad,16);return;}
            double l=sqrt(l2),fac=k*(d-l)/l;
            f.x+=fac*X;f.z+=fac*Z;f.w+=.25*k*(d-l)*(d-l);real2+=rate;
        }
    }
    maxPositive(rates,near2);maxPositive(rates+1,real2);
    f.x*=im[i];f.z*=im[i];
    double4 v=halfkick(p[i],f,g[6]);
    if(!(v.x*v.x+v.z*v.z<C2*1.e-8)){atomicOr(bad,32);return;}
    p[i]=v;acc[i]=f;
}

extern "C" __global__ void planarAccept(const double4* q,double* g,double* rates,int* control){
    if(control[1])return;
    __shared__ double mins[256];
    double low=1.e100;
    for(int k=threadIdx.x;k<width;k+=256)low=fmin(low,q[width*k].z);
    mins[threadIdx.x]=low;__syncthreads();
    for(int stride=128;stride;stride/=2){
        if(threadIdx.x<stride)mins[threadIdx.x]=fmin(mins[threadIdx.x],mins[threadIdx.x+stride]);
        __syncthreads();
    }
    if(!threadIdx.x){
        double phase=g[6]*sqrt(rates[1]);
        if(!(phase<=.45)){control[1]=64;return;}
        rates[2]=fmax(rates[2],phase);
        g[8]=mins[0];
        g[9]=rates[0];g[10]=rates[2];
        if(g[11]<0. && mins[0]>=A)g[11]=g[5];
        ++control[0];
        if(mins[0]>=A+SIDE)control[1]=128;
        else if(g[5]>=rates[3]-1.e-12){g[5]=rates[3];control[1]=256;}
    }
}
