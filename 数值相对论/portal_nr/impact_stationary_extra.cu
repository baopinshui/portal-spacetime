
// Strict counterpart of impact_material_jit._kinematics. The signed map
// can also be evaluated on a sign-normalized phase in the thermal step.
__device__ inline bool check_metric(const M gamma,double det) {
    return gamma[0][0]>0. && gamma[0][0]*gamma[1][1]>gamma[0][1]*gamma[1][0] && det>0.;
}

extern "C" __global__ void velocity(int count,const double* g,const double* p,
        const double* D,const double* b,const double* r,double* v,double* proper,int* error) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    double mass=r[id];
    if(!(mass!=0. && isfinite(mass))) {atomicOr(error,1);return;}
    g+=16*id; p+=3*id; D+=9*id; b+=3*id;
    M gamma,inv,A,Mt; V beta,x,u,rhs,speed;
    double det,a2=metric(g,gamma,inv,beta,det);
    if(!check_metric(gamma,det) || !(a2>0.)) {atomicOr(error,2);return;}
    double alpha=sqrt(a2);
    EACH(i) {
        rhs[i]=(p[i]+(dot(D+3*i,beta)-b[i]))/mass;
        EACH(j) A[i][j]=(alpha/mass)*D[3*i+j];
    }
    double G=1.;
    #pragma unroll 1
    for(int iter=0;iter<16;++iter) {
        EACH(i) EACH(j) Mt[i][j]=A[i][j]+G*gamma[i][j];
        if(!check_metric(Mt,det_inverse(Mt,inv))) {atomicOr(error,2);return;}
        EACH(i) x[i]=dot(inv[i],rhs);
        EACH(i) u[i]=dot(gamma[i],x);
        double h=1./(G*G)+dot(x,u);
        double slope=1./(G*G*G);
        EACH(i) slope+=u[i]*dot(inv[i],u);
        double delta=h*(h-1.)/((sqrt(h)+1.)*slope);
        if(fabs(delta)<=3.e-15*G)break;
        G+=delta;
    }
    EACH(i) x[i]*=G;
    EACH(i) u[i]=dot(gamma[i],x);
    double norm=sqrt(1.+dot(x,u)),tau=alpha/norm;
    EACH(i) speed[i]=alpha*x[i]/norm-beta[i];
    double s=-g[0],res=0.;
    EACH(i) {
        u[i]=dot(gamma[i],speed)+g[4*(i+1)];
        s-=speed[i]*(u[i]+g[4*(i+1)]);
        double f=dot(D+3*i,speed)+b[i]+(mass/tau)*u[i]-p[i];
        res+=f*f;
    }
    if(!(s>0.)) {atomicOr(error,4);return;}
    if(!(res<=1.e-20*(mass*mass+dot(p,p)))) {atomicOr(error,8);return;}
    proper[id]=tau;
    EACH(i) v[3*id+i]=speed[i];
}

// The first two SBP rows each have exactly two nonzero columns. Their
// product must round in the same column order as the reference BLAS call.
extern "C" __global__ void direction(int count,int n,int nz,double dx,const Label* labels,
        const double* d,const double* coeff,double* Q,int* error) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    int i=id/nz/n%n,j=id/nz%n,k=id%nz;
    const Label& label=labels[i*n+j];
    int base=id<count/2?0:count/2;
    M a;
    EACH(t) {
        double shift=d[3*base+t];
        double c=d[3*id+t]-shift;
        int s=n*nz;
        double left=i?d[3*(id-s)+t]-shift:c;
        double right=i<n-1?d[3*(id+s)+t]-shift:c;
        double x=coeff[(t+1)*n+i]==0.?right*coeff[i]-left*coeff[i]:__fma_rn(right,coeff[i],-left*coeff[i]);
        left=j?d[3*(id-nz)+t]-shift:c;
        right=j<n-1?d[3*(id+nz)+t]-shift:c;
        double y=coeff[(t+1)*n+j]==0.?right*coeff[j]-left*coeff[j]:__fma_rn(right,coeff[j],-left*coeff[j]);
        left=d[3*(id+(k==0?nz-1:-1))+t]-shift;
        right=d[3*(id+(k==nz-1?1-nz:1))+t]-shift;
        double z=(.25*(right-c)+.75*(c-left))/dx;
        a[t][0]=(t==0?label.scale[0]:0.)+x*label.scale[0];
        a[t][1]=(t==1?label.scale[1]:0.)+y*label.scale[1];
        a[t][2]=(t==2?label.scale[2]:0.)+z*label.scale[2];
    }
    M inv;
    double jac=det_inverse(a,inv);
    if(!(jac>0. && isfinite(jac))) {atomicOr(error,1);return;}
    EACH(t) EACH(u) Q[9*id+3*t+u]=a[t][u];
}


// Positive-control certificate for trilinear cells. One 128-thread block
// constructs all tensor Bernstein coefficients of a moving hexahedron.
__device__ inline double triple(const V a,const V b,const V c) {
    return a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]);
}
__device__ inline void bisect(double a[][4],int i,int s) {
    #pragma unroll
    for(int j=0;j<4;++j) {
        double mid=a[i+2*s][j],left=.5*(a[i][j]+mid),right=.5*(mid+a[i+4*s][j]);
        a[i+s][j]=left;
        a[i+2*s][j]=.5*(left+right);
        a[i+3*s][j]=right;
    }
}
__device__ inline void extreme(double& x,double& y,double& z) {
    #pragma unroll
    for(int k=16;k;k/=2) {
        x=fmin(x,__shfl_down_sync(0xffffffff,x,k));
        y=fmin(y,__shfl_down_sync(0xffffffff,y,k));
        z=fmax(z,__shfl_down_sync(0xffffffff,z,k));
    }
}
extern "C" __global__ void cells(int count,int n,int nz,double dx,const Label* labels,
        int base,const double* d,const double* v,double* polys,double* info) {
    const int u=threadIdx.x,row=blockIdx.x+base;
    __shared__ double e[12][3],w[12][3],c[64][4],p[125][4],ext[4][3];
    if(u<12) {
        int k=row%nz,j=(row/nz)%(n-1),i=(row/nz/(n-1))%(n-1);
        int id=(row/nz/(n-1)/(n-1))*n*n*nz+(i*n+j)*nz+k;
        int a=(u%4)/2,b=u%2,s=n*nz,f=k==nz-1?1-nz:1;
        int axis=u/4;
        int start=id+(axis==0?a*nz+b*f:axis==1?a*s+b*f:a*s+b*nz);
        int end=start+(axis==0?s:axis==1?nz:f);
        double h=axis==2?dx:labels[i*n+j].pitch[2*axis];
        EACH(t) {
            e[u][t]=(d[3*end+t]-d[3*start+t])/h+(t==axis);
            w[u][t]=(v[3*end+t]-v[3*start+t])/h;
        }
    }
    __syncthreads();
    if(u<64) {
        int a=u/16,b=u/4%4+4,z=u%4+8;
        const double* x=e[a],*y=e[b],*l=e[z],*r=w[a],*s=w[b],*t=w[z];
        c[u][0]=triple(x,y,l);
        c[u][1]=triple(r,y,l)+triple(x,s,l)+triple(x,y,t);
        c[u][2]=triple(r,s,l)+triple(r,y,t)+triple(x,s,t);
        c[u][3]=triple(r,s,t);
    }
    __syncthreads();
    double inf=1.7976931348623157e308,corner=inf;
    if(u<27) {
        int I=u/9,J=(u/3)%3,K=u%3;
        double f=1./((1+(I==1))*(1+(J==1))*(1+(K==1)));
        double q[4]={};
        // Preserve (a,b,c) nesting of the original 64-term expansion.
        for(int y=J==2;y<=int(J>0);++y)
            for(int z=K==2;z<=int(K>0);++z)
                for(int x=I==2;x<=int(I>0);++x) {
                    int off=16*(2*y+z)+4*(2*x+(K-z))+2*(I-x)+(J-y);
                    for(int t=0;t<4;++t)q[t]+=f*c[off][t];
                }
        if(f==1.)corner=q[0];
        for(int t=0;t<4;++t)p[50*I+10*J+2*K][t]=polys[(blockIdx.x*27+u)*4+t]=q[t];
    }
    __syncthreads();
    if(u<9)bisect(p,10*(u/3)+2*(u%3),25);
    __syncthreads();
    if(u<15)bisect(p,25*(u/3)+2*(u%3),5);
    __syncthreads();
    if(u<25)bisect(p,5*u,1);
    __syncthreads();
    double low=inf,rate=0.;
    if(u<125) {
        low=p[u][0];
        if(low>0.) {
            if(p[u][1]<0.)rate=-p[u][1]/low;
            if(p[u][2]<0.)rate+=sqrt(-p[u][2]/low);
            if(p[u][3]<0.)rate+=pow(-p[u][3]/low,1./3.);
        }
    }
    extreme(low,corner,rate);
    if(u%32==0) {
        ext[u/32][0]=low; ext[u/32][1]=corner; ext[u/32][2]=rate;
    }
    __syncthreads();
    if(u<32) {
        low=u<4?ext[u][0]:inf;
        corner=u<4?ext[u][1]:inf;
        rate=u<4?ext[u][2]:0.;
        extreme(low,corner,rate);
        if(u==0) {
            info[3*blockIdx.x]=low;
            info[3*blockIdx.x+1]=corner;
            info[3*blockIdx.x+2]=rate;
        }
    }
}


extern "C" __global__ void controls(const double* poly,const int* ids,double* selected) {
    int row=blockIdx.x,k=threadIdx.x;
    if(k<108)selected[row*108+k]=poly[ids[row]*108+k];
}
