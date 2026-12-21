// Site order is by signed Chebyshev distance from the fine core.
// A row is a complete z-circle. Adjacent threads traverse the circle.
__device__ __forceinline__ int site(const int* rows,int p){
    return rows[p/Z]*Z+p%Z;
}
__device__ __forceinline__ bool edge(int k){
    int x=k/Z/NY,y=k/Z%NY;
    return x==0 || x==NX-1 || y==0 || y==NY-1;
}

// Reuse the h F(t) prepared for both rates. Store the old state and
// residual only in the overlap, never in another volume-sized array.
extern "C" __global__ void coarse_start(
    double* u,double* r,double* matter,double* scratch,
    const int* rows,int n,int strip,int* fail){
    int p=blockIdx.x*blockDim.x+threadIdx.x;
    if(p>=10*n)return;
    int l=p/n,j=p%n,k=site(rows,j),i=l*GN+k,v=i+10*GN;
    double g0=u[i],v0=u[v],rg=r[i],rv=r[v];
    if(j<strip){
        scratch[l*strip+j]=g0;
        scratch[(l+10)*strip+j]=v0;
        scratch[(l+20)*strip+j]=rg;
        scratch[(l+30)*strip+j]=rv;
    }
    if(edge(k)){
        r[i]=g0;r[v]=v0;
        return;
    }
    // The momentum midpoint needs A0 and Aend. Here rv=h*A0.
    matter[i]=.5*v0+.25*rv;
    r[i]=2.*rg;r[v]=2.*rv;
    double g=g0+(1./3.)*(2.*rg),w=v0+(1./3.)*(2.*rv);
    if(!(isfinite(g) && isfinite(w)))atomicCAS(fail,0,9);
    u[i]=g;u[v]=w;
}

// Courant is nonnegative and finite (checked by the full gravity stage).
// Reduce the selected exterior rows without gathering a full volume.
extern "C" __global__ void outer_max(
    const double* values,const int* rows,int n,unsigned long long* out){
    int p=blockIdx.x*blockDim.x+threadIdx.x;
    int lane=threadIdx.x;
    __shared__ double maxima[256];
    maxima[lane]=p<n ? values[site(rows,p)] : 0.;
    __syncthreads();
    for(int step=128;step>0;step/=2){
        if(lane<step)maxima[lane]=fmax(maxima[lane],maxima[lane+step]);
        __syncthreads();
    }
    if(lane==0)atomicMax(out,(unsigned long long)__double_as_longlong(maxima[0]));
}

extern "C" __global__ void update_rows(
    double* u,const double* r,const int* rows,int n,double b,int* fail){
    int p=blockIdx.x*blockDim.x+threadIdx.x;
    if(p>=20*n)return;
    int k=site(rows,p%n);
    if(edge(k))return;
    int i=p/n*GN+k;
    double w=u[i]+b*r[i];
    if(!isfinite(w))atomicCAS(fail,0,9);
    u[i]=w;
}

// After the coarse advance, u holds the endpoint, r the midpoint.
// Outside the overlap keep the endpoint in r. Inside, save it in
// scratch and restore the fine initial data and h F(t) to u and r.
extern "C" __global__ void coarse_done(
    double* u,double* r,double* matter,double* scratch,
    const int* rows,int n,int strip){
    int p=blockIdx.x*blockDim.x+threadIdx.x;
    if(p>=20*n)return;
    int l=p/n,j=p%n,i=l*GN+site(rows,j);
    if(l<10)matter[i]=0.;
    double end=u[i],middle=r[i];
    if(j<strip){
        int a=l*strip+j,b=a+20*strip;
        u[i]=scratch[a];r[i]=scratch[b];
        scratch[a]=end;scratch[b]=middle;
    }else{
        u[i]=middle;r[i]=end;
    }
}

extern "C" __global__ void restore(
    double* u,const double* r,const double* scratch,
    const int* rows,int n,int strip,int offset,int middle){
    int p=blockIdx.x*blockDim.x+threadIdx.x;
    if(p>=20*n)return;
    int l=p/n,j=p%n+offset,i=l*GN+site(rows,j);
    u[i]=j<strip ? scratch[(l+20*middle)*strip+j] : r[i];
}
