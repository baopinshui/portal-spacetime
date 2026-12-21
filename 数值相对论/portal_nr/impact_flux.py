"""Covariant conservation on the *same* Cartesian grid as the GH metric.

Store delta(sqrt(-g) T^0a); obtain the six spatial components from the
elastic variation. Subtract the transported cold branches in every flux
and connection. The direct four momenta from the action remain available
as a separate consistency diagnostic; no matter state is projected.
"""
import numpy as np
if __package__:
    from . import impact_gravity as gh
else:
    import impact_gravity as gh
cp=gh.cp

_CODE=gh._SOURCE.partition('struct Result')[0]+r"""
__device__ double rootg(const double *g,const M inv){
    double a=g[5],c=g[6],d=g[7],e=g[10],f=g[11],h=g[15];
    double d3=a*(e*h-f*f)+c*(d*f-c*h)+d*(c*f-d*e);
    return sqrt(-d3/inv[0][0]);
}

__device__ __noinline__ void background(const double *g,const double *T,M S){
    M b;
    inverse(g,b);
    double vol=rootg(g,b);
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=0;j<4;j++){
        double x=0.;
        #pragma unroll
        for(int a=0;a<4;a++)for(int l=0;l<4;l++)x+=b[i][a]*b[j][l]*T[4*a+l];
        S[i][j]=vol*x;
    }
}
__device__ __noinline__ void source(const double *g,const double *gt,const M S,
                                  const int *step,double r,double *out,const double *A,const double *B){
    D grad;
    M inv;
    inverse(g,inv);
    gradient(g,gt,step,r,grad);
    refine(grad,A,B);
    double low[4];
    #pragma unroll
    for(int i=0;i<4;i++){
        double f=0.;
        #pragma unroll
        for(int a=0;a<4;a++)for(int b=0;b<4;b++)
            f+=(grad[a][i][b]-.5*grad[i][a][b])*S[a][b];
        low[i]=f;
    }
    #pragma unroll
    for(int i=0;i<4;i++){
        out[i]=0.;
        #pragma unroll
        for(int j=0;j<4;j++)out[i]+=inv[i][j]*low[j];
    }
}
extern "C" __global__ void conservation(const double *G,const double *V,
 const double *G0,const double *V0,const double *G1,const double *V1,const double *T1,
 const double *G2,const double *V2,const double *T2,const double *dS,
 int nx,int ny,int nz,double r,double *dt,double *stress,const double *ad,const double *bd){
    int k=blockIdx.x*blockDim.x+threadIdx.x;
    if(k>=nx*ny*nz)return;
    int i=k/(ny*nz),j=k/nz%ny,l=k%nz;
    int h=16*k;
    const int step[4]={0,16*ny*nz,16*nz,16};
    M S,A,B,R,b;
    bool left=false,right=false;
    for(int a=0;a<16;a++){
        left|=(T1[h+a]!=0.);
        right|=(T2[h+a]!=0.);
    }
    background(G1+h,T1+h,A);
    background(G2+h,T2+h,B);
    #pragma unroll
    for(int a=0;a<4;a++)for(int q=0;q<4;q++){
        R[a][q]=A[a][q]+B[a][q];
        S[a][q]=R[a][q]+dS[h+4*a+q];
    }
    // Same rounding order on the two sides of the stationary subtraction.
    inverse(G+h,b);
    double vol=rootg(G+h,b);
    M b0;
    inverse(G0+h,b0);
    double vol0=rootg(G0+h,b0);
    #pragma unroll
    for(int a=0;a<4;a++)for(int q=a;q<4;q++){
        double x=0.,y=0.;
        #pragma unroll
        for(int m=0;m<4;m++)for(int n=0;n<4;n++){
            x+=G[h+4*a+m]*G[h+4*q+n]*S[m][n];
            y+=G0[h+4*a+m]*G0[h+4*q+n]*R[m][n];
        }
        double z=x/vol;
        if(!(left&&right))z-=y/vol0;
        else z-=T1[h+4*a+q]+T2[h+4*a+q];
        stress[h+4*a+q]=stress[h+4*q+a]=z;
    }
    if(i==0||i+1==nx||j==0||j+1==ny||l==0||l+1==nz)return;
    double c[4],ca[4],cb[4]={};
    const double *derA=ad?ad+3*h:0,*derB=bd?bd+3*h:0;
    source(G+h,V+h,S,step,r,c,derA,derB);
    if(left&&right){
        source(G1+h,V1+h,A,step,r,ca,derA,0);
        source(G2+h,V2+h,B,step,r,cb,0,derB);
    }else source(G0+h,V0+h,R,step,r,ca,derA,derB);
    #pragma unroll
    for(int a=0;a<4;a++){
        double x=0.;
        #pragma unroll
        for(int m=1;m<4;m++)
            x+=dS[h+step[m]+4*m+a]-dS[h-step[m]+4*m+a];
        dt[4*k+a]=-.5*r*x+((ca[a]+cb[a])-c[a]);
    }
}
"""
_kernel=cp.RawKernel(_CODE,'conservation')

def rhs(g,gt,dense,M,dx,A,B,spatial=None):
    eta=np.diag([-1.,1.,1.,1.])
    g0=A[0]+(B[0]-eta)
    v0=A[1]+B[1]
    S=dense.copy()
    S[...,0,:]=S[...,:,0]=M
    n=int(np.prod(g.shape[:3]))
    dt=cp.zeros(M.shape,dtype=cp.float64)
    d=cp.empty(g.shape,dtype=cp.float64)
    fields=tuple(cp.asarray(x,order='C') for x in (g,gt,g0,v0,*A[:3],*B[:3],S))
    gradients=gh.cold_corrections(A,B,dx,spatial)
    _kernel(((n+127)//128,),(128,),(*fields,*map(np.int32,g.shape[:3]),np.float64(1./dx),dt,d,*gradients))
    delta=d.get()
    return A[2]+B[2]+delta,delta,dt.get()
