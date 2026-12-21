// Live fields stay in binary64. Only the chart transforms use explicit
// fused multiply-add, matching the CPU's BLAS convention.
extern "C" __global__ void stage(const double *x,const double *k1,const double *k2,
    const double *k3,double h,double *dst,int count) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<count)dst[i]=x[i]+h*(k2?(2.*k1[i]+3.*k2[i]+4.*k3[i]):k1[i]);
}

extern "C" __global__ void mask_rate(double* a,double* v,const unsigned char* active,int count){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<count && !active[i/16]){a[i]=0.;v[i]=0.;}
}

extern "C" __global__ void take_rows(const double* field,const int* indices,double* y,int count){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<count)y[i]=field[16*indices[i/16]+i%16];
}

extern "C" __global__ void spline(const double *p,const double *a,const double *b,
    double *u,double *v,int count,int nx,int ny,int nz,double h,double x0,double y0,double z0,
    int derivatives,int *err){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=16*count)return;
    int id=i/16,m=i%16;
    const double origins[3]={x0,y0,z0};
    const int shape[3]={nx,ny,nz+4};
    double wt[3][3],dw[3][3];
    int c[3];
    #pragma unroll
    for(int k=0;k<3;k++){
        double s=(p[3*id+k]-origins[k])/h;
        int j=int(floor(s+.5));
        if(!(j>=1 && j<shape[k]-1)){atomicOr(err,1);return;}
        c[k]=j;
        double d=s-j;
        wt[k][0]=.5*((.5-d)*(.5-d));
        wt[k][1]=.75-d*d;
        wt[k][2]=.5*((.5+d)*(.5+d));
        dw[k][0]=d-.5;dw[k][1]=-2.*d;dw[k][2]=d+.5;
    }
    double s=0.,r=0.,sx=0.,sy=0.,sz=0.,rx=0.,ry=0.,rz=0.;
    #pragma unroll
    for(int l=0;l<3;l++)for(int j=0;j<3;j++)for(int k=0;k<3;k++){
        int z=(c[2]+k-3+nz)%nz;
        int at=16*(((c[0]+l-1)*ny+c[1]+j-1)*nz+z)+m;
        double x=a[at],y=b[at];
        double w=wt[0][l]*wt[1][j]*wt[2][k];
        s+=x*w; r+=y*w;
        if(derivatives){
            double fx=dw[0][l]*wt[1][j]*wt[2][k]/h;
            double fy=wt[0][l]*dw[1][j]*wt[2][k]/h;
            double fz=wt[0][l]*wt[1][j]*dw[2][k]/h;
            sx+=x*fx;sy+=x*fy;sz+=x*fz;
            rx+=y*fx;ry+=y*fy;rz+=y*fz;
        }
    }
    u[i]=s;v[i]=r;
    if(derivatives){
        int t=16*count+48*id+m;
        u[t]=sx;u[t+16]=sy;u[t+32]=sz;
        v[t]=rx;v[t+16]=ry;v[t+32]=rz;
    }
}

extern "C" __global__ void metric_check(const double* base,const double* du,const int* index,
    int count,double *mins,int *error){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    int k=16*index[i];
    double g[16];
    #pragma unroll
    for(int j=0;j<16;j++)g[j]=base[k+j]+du[k+j];
    double x=g[5],y=g[10]-(g[6]*g[6])/x;
    double a=g[11]-g[6]*g[7]/x;
    double z=g[15]-(g[7]*g[7])/x-a*a/y;
    double u=g[2]-g[6]*g[1]/x;
    double v=g[3]-g[7]*g[1]/x-a*u/y;
    double l=-g[0]+(g[1]*g[1])/x+u*u/y+v*v/z;
    if(!(x>0. && y>0. && z>0.))atomicOr(error,1);
    if(!(l>0. && isfinite(l)))atomicOr(error,2);
    mins[i]=1./l;mins[count+i]=x*y*z;
}

extern "C" __global__ void predictor(const double* g,const double* dg,const double* u,
    const double *v,double ds,double *out,int count,int derivative){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    out[i]=g[i]+u[i]+ds*v[i];
    if(derivative){
        int j=i/16,m=i%16;
        double* jet=out+count+j*64+m;
        jet[0]=v[i];
        #pragma unroll
        for(int k=0;k<3;k++){
            int q=count+j*48+16*k+m;
            jet[16*(k+1)]=dg[q-count]+u[q]+ds*v[q];
        }
    }
}

// Sommerfeld normal difference and tangential upwinding on the outer box.
// Read the old interior acceleration, as in Boundary.response. Each first
// neighbour is strictly inside; edge and corner normals point diagonally.
extern "C" __global__ void radiation(const double *g,const double *v,double *a,
    const int *edges,const double *params,int sy,int sz,double h,int n,int *err) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=n)return;
    int i=edges[3*id],j=edges[3*id+1],k=edges[3*id+2];
    const double *normal=params+5*id;
    const double *q=g+16*i;
    double A=q[5],B=q[6],C=q[7],D=q[9],E=q[10],F=q[11],H=q[13],I=q[14],J=q[15];
    double M[9]={E*J-F*I,C*I-B*J,B*F-C*E,F*H-D*J,A*J-C*H,C*D-A*F,D*I-E*H,B*H-A*I,A*E-B*D};
    double det=A*M[0]+B*M[3]+C*M[6];
    if(!(A>0. && M[8]>0. && det>0.)){atomicOr(err,1);return;}
    double b[3],u[3],drift[3];
    #pragma unroll
    for(int l=0;l<9;l++)M[l]/=det;
    #pragma unroll
    for(int l=0;l<3;l++){
        b[l]=M[3*l]*q[4]+M[3*l+1]*q[8]+M[3*l+2]*q[12];
        u[l]=(M[3*l]*normal[0]+M[3*l+2]*normal[2])+M[3*l+1]*normal[1];
    }
    double alpha=q[4]*b[0]+q[8]*b[1]+q[12]*b[2]-q[0];
    if(!(alpha>0.)){atomicOr(err,2);return;}
    double norm=(normal[0]*u[0]+normal[2]*u[2])+normal[1]*u[1];
    double factor=sqrt(alpha/norm);
    #pragma unroll
    for(int l=0;l<3;l++)drift[l]=-b[l]+factor*u[l];
    double speed=(normal[0]*drift[0]+normal[2]*drift[2])+normal[1]*drift[1];
    if(!(speed>0.)){atomicOr(err,4);return;}
    int offset[3]={sy*sz,sz,1};
    #pragma unroll
    for(int m=0;m<16;m++){
        const double *r=v+m;
        double d=r[16*i]-r[16*j],gradient=(d-(r[16*j]-r[16*k]))/normal[3];
        double result=a[16*j+m]-speed*(gradient+d/normal[4]);
        #pragma unroll
        for(int axis=0;axis<3;axis++){
            if(normal[axis]!=0. || drift[axis]==0.)continue;
            int step=drift[axis]>0.?offset[axis]:-offset[axis];
            double prev=r[16*(i-step)]-r[16*(j-step)];
            result-=(fabs(drift[axis])/h)*(d-prev);
        }
        a[16*i+m]=result;
    }
}

// Active masks and all irregular gathers use ascending site indices.
extern "C" __global__ void occupied(const double *x,unsigned char *mask,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=n)return;
    bool any=false;
    #pragma unroll
    for(int j=0;j<16;j++)any|=(x[16*i+j]!=0.);
    mask[i]=any;
}
extern "C" __global__ void update(double *x,const int *idx,const double *a,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<n)x[16*idx[i/16]+i%16]+=a[i];
}
extern "C" __global__ void source(const double *a,const double *b,double *out,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<n)out[i]=1.5*(b?b[i]:0.)-.5*(a?a[i]:0.);
}
extern "C" __global__ void lower(const double *g,const double *rho,const int *idx,
    const double *norm,double *T,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=n)return;
    int j=16*idx[i]; const double *u=g+16*i,*y=rho+j;
    double tmp[16]={};
    #pragma unroll
    for(int a=0;a<4;a++)for(int b=0;b<4;b++)for(int k=0;k<4;k++)
        tmp[4*a+b]=fma(u[4*a+k],y[4*k+b],tmp[4*a+b]);
    #pragma unroll
    for(int a=0;a<4;a++)for(int b=0;b<4;b++){
        double c=0.;
        #pragma unroll
        for(int k=0;k<4;k++)c=fma(tmp[4*a+k],u[4*k+b],c);
        T[j+4*a+b]=c/norm[i];
    }
}


extern "C" __global__ void integrate(const double *cold,double *source,double *sum,
    double fraction,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<n){
        double a=(source[i]-cold[i])*fraction;
        if(sum)sum[i]+=a;
        else source[i]=a;
    }
}
