
// Fixed proper-length high-pass specialization when each ray terminates
// on its first edge. Longer rays use the general multi-edge quadrature.
#define SIX(i) _Pragma("unroll") for(int i=0;i<6;++i)
#define EPS 2.220446049250313080847263336181640625e-16
__device__ inline int neighbor(int id,int q,int n,int nz) {
    int pos=q<2?id/(nz*n)%n:q<4?id/nz%n:id%nz;
    int stride=q<2?nz*n:q<4?nz:1;
    if(q&1) {
        if(q<4 && pos==n-1)return -1;
        return id+stride-(q>=4 && pos==nz-1?nz:0);
    }
    if(q<4 && pos==0)return -1;
    return id-stride+(q>=4 && pos==0?nz:0);
}

// Restore the incoming ascending order of the transpose, including the
// two distinct seam neighbors. src[3] normally represents this node.
__device__ inline void incoming(int id,int n,int nz,int* src,int* dir) {
    int adj[7]={0,2,4,6,5,3,1};
    if(id%nz==0) {adj[2]=6;adj[3]=5;adj[4]=4;}
    else if(id%nz==nz-1) {adj[2]=5;adj[3]=4;adj[4]=6;}
    #pragma unroll
    for(int k=0;k<7;++k) {
        int q=adj[k];
        src[k]=q==6?id:neighbor(id,q,n,nz);
        dir[k]=q==6?6:q^1;
    }
}

struct RayRow {double b[7],norm;};
struct WaveMode {double change[3],strength,work;};
extern "C" __global__ void stars(int count,int n,int nz,double length,double period,
    const double* scale,const double* x,const double* g,const double* D,const double* R,
    const double* vol,double* mobility,double* alpha,double* W,RayRow* rows,int* stats,int* err) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    M gamma,inv,A; V beta;
    double det,alp=sqrt(metric(g+16*id,gamma,inv,beta,det));
    alpha[id]=alp;
    EACH(j) EACH(k) A[j][k]=D[9*id+3*j+k]+R[id]/alp*gamma[j][k];
    if(!check_metric(A,det_inverse(A,inv))) {atomicOr(err,1);return;}
    double mob=0.;
    EACH(j)mob=fmax(mob,scale[j]*(fabs(inv[j][0])*scale[0]+fabs(inv[j][1])*scale[1]+fabs(inv[j][2])*scale[2]));
    mobility[id]=mob/vol[id];
    double B[3][6]={},w[6]={};
    int nr=0,nc=0,nrows=0;
    #pragma unroll 1
    for(int q=0;q<6;++q) {
        int j=neighbor(id,q,n,nz);
        if(j<0)continue;
        V delta,dr;
        EACH(k) {
            dr[k]=x[3*j+k]-x[3*id+k];
            if(k==2 && q==4 && j>id)dr[k]-=period;
            if(k==2 && q==5 && j<id)dr[k]+=period;
            delta[k]=dr[k]/scale[k];
        }
        double dd=0.;
        EACH(k) EACH(l) {
            int z=4*(k+1)+l+1;
            dd+=.5*(g[16*id+z]+g[16*j+z])*delta[k]*delta[l];
        }
        if(!(dd>0.)) {atomicOr(err,2);return;}
        double h=sqrt(dd);
        if(h<length) {atomicOr(err,4);return;}
        ++nr; nc+=(h>length*(1.+16.*EPS));
        w[q]=.5*(length/h);
        EACH(k) B[k][q]=w[q]*dr[k];
    }
    SIX(q) W[6*id+q]=w[q];
    EACH(k) {
        double norm=0.,sq=0.;
        SIX(q) norm+=B[k][q]*B[k][q];
        for(int rep=0;rep<2;++rep)for(int j=0;j<k;++j) {
            double proj=0.;
            SIX(q) proj+=B[k][q]*B[j][q];
            SIX(q) B[k][q]-=proj*B[j][q];
        }
        SIX(q) sq+=B[k][q]*B[k][q];
        SIX(q) B[k][q]=sq>(16.*EPS)*(16.*EPS)*norm?B[k][q]/sqrt(sq):0.;
    }
    #pragma unroll 1
    for(int a=0;a<3;++a) {
        RayRow row={};
        if(w[2*a]!=0. && w[2*a+1]!=0.) {
            row.b[2*a]=row.b[2*a+1]=.5;
            EACH(k) {
                double proj=.5*(B[k][2*a]+B[k][2*a+1]);
                SIX(q) row.b[q]-=proj*B[k][q];
            }
            SIX(q) {
                row.b[6]-=row.b[q]*w[q];
                row.norm+=fabs(row.b[q])*w[q];
            }
            row.norm+=fabs(row.b[6]);
            if(row.norm<=32.*EPS)row.norm=0.;
            else ++nrows;
        }
        rows[3*id+a]=row;
    }
    stats[4*id]=nr;
    stats[4*id+1]=nc;
    stats[4*id+2]=nrows;
}

extern "C" __global__ void loads(int count,int n,int nz,const double* gain,
        const double* mob,const double* w,const RayRow* rows,double* load) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    int src[7],dir[7];
    incoming(id,n,nz,src,dir);
    double sum=0.;
    #pragma unroll 1
    for(int k=0;k<7;++k) {
        int j=src[k],q=dir[k];
        if(j<0)continue;
        EACH(a) {
            const RayRow& row=rows[3*j+a];
            sum+=gain[j]*row.norm*fabs(row.b[q])*(q==6?1.:w[6*j+q])*mob[id];
        }
    }
    load[id]=sum;
}

extern "C" __global__ void modes(int count,int n,int nz,const double* v,const double* bias,
        const double* scale,const double* gain,const double* w,const RayRow* rows,
        const double* load,WaveMode* output,int* stats) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    int limited=0;
    #pragma unroll 1
    for(int a=0;a<3;++a) {
        const RayRow& row=rows[3*id+a];
        WaveMode m={};
        if(row.norm>0.) {
            double s=load[id];
            V error={},absolute={};
            #pragma unroll 1
            for(int q=0;q<6;++q) {
                if(row.b[q]==0.)continue;
                int j=neighbor(id,q,n,nz);
                if(j<0)continue;
                s=fmax(s,load[j]);
                double c=row.b[q]*w[6*id+q];
                EACH(k) {
                    double xi=v[3*id+k],xj=v[3*j+k];
                    double vi=(xi-bias[3*id+k])*scale[k],vj=(xj-bias[3*j+k])*scale[k];
                    double ai=xi*scale[k],aj=xj*scale[k];
                    m.change[k]+=c*(vj-vi);
                    error[k]+=fabs(c)*(fabs(vj)+fabs(vi));
                    absolute[k]+=c*(aj-ai);
                    error[k]+=fabs(c)*(fabs(aj)+fabs(ai));
                }
            }
            EACH(k) if(fabs(m.change[k])<=32.*EPS*error[k])m.change[k]=0.;
            m.strength=gain[id];
            if(s>1.) {m.strength/=s;++limited;}
            double power=dot(absolute,m.change),square=dot(m.change,m.change);
            if(power<=0. || square==0.) {
                EACH(k) m.change[k]=0.;
                power=0.;
            } else if(power<square) {
                double ratio=power/square;
                EACH(k) m.change[k]*=ratio;
                power*=ratio;
            }
            m.work=m.strength*power/row.norm;
        }
        output[3*id+a]=m;
    }
    stats[4*id+3]=limited;
}

extern "C" __global__ void impulses(int count,int n,int nz,const double* weights,
        const RayRow* rows,const WaveMode* modes,double* I,double* budget,double* edges) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    int src[7],dir[7];
    incoming(id,n,nz,src,dir);
    V sum={}; M edge={};
    double work=0.;
    #pragma unroll 1
    for(int l=0;l<7;++l) {
        int j=src[l],q=dir[l];
        if(j<0)continue;
        #pragma unroll 1
        for(int a=0;a<3;++a) {
            const WaveMode& m=modes[3*j+a];
            const RayRow& row=rows[3*j+a];
            if(q==6) {
                work+=fabs(row.b[6])*m.work;
                SIX(t) {
                    double w=weights[6*j+t];
                    EACH(k) {
                        double f=-m.strength*row.b[t]*m.change[k];
                        sum[k]-=f*w;
                        if(t%2)edge[t/2][k]-=f*w;
                    }
                }
            } else {
                double w=weights[6*j+q];
                work+=fabs(row.b[q])*w*m.work;
                EACH(k) {
                    double f=-m.strength*row.b[q]*m.change[k];
                    sum[k]+=f*w;
                    if(q%2==0)edge[q/2][k]+=f*w;
                }
            }
        }
    }
    EACH(t) {
        I[3*id+t]=sum[t];
        EACH(k) edges[9*id+3*t+k]=edge[t][k];
    }
    budget[id]=work;
}


extern "C" __global__ void heating(int count,const double* g,const double* D,const double* R,
        const double* v,const double* h,const double* dp,const double* work,const double* cold,
        double* heat,double* defect,int* error) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    if(work[i]==0.) {heat[i]=defect[i]=0.;return;}
    M gamma,inv,B;
    V beta,z,gz,rhs,dz,gdz;
    double det;
    metric(g+16*i,gamma,inv,beta,det);
    EACH(k) z[k]=v[3*i+k]+beta[k];
    EACH(k) gz[k]=dot(gamma[k],z);
    double old=R[i]/h[i],d=old*(h[i]-cold[i])/cold[i],sq=h[i]*h[i];
    #pragma unroll 1
    for(int iter=0;iter<16;++iter) {
        double next=old+d;
        EACH(j) {
            rhs[j]=dp[3*i+j]-d*gz[j];
            EACH(k) B[j][k]=D[9*i+3*j+k]+next*gamma[j][k];
        }
        if(!check_metric(B,det_inverse(B,inv))) {atomicOr(error,1);return;}
        EACH(j) dz[j]=dot(inv[j],rhs);
        double elastic=0.;
        EACH(j) {
            gdz[j]=dot(gamma[j],dz);
            elastic+=.5*dz[j]*dot(D+9*i+3*j,dz);
            rhs[j]=gz[j]+gdz[j];
        }
        double cross=dot(gz,dz),stretch=dot(gdz,dz);
        double f=sq*d-next*cross+elastic-work[i],slope=sq-2.*cross-stretch;
        EACH(j) slope+=next*rhs[j]*dot(inv[j],rhs);
        double scale=fabs(sq*d)+elastic+work[i];
        EACH(j) EACH(k)
            scale+=next*fabs(gz[j]*inv[j][k])*(fabs(dp[3*i+k])+fabs(d*gz[k]));
        if(!(next>0. && slope>0.)) {atomicOr(error,2);return;}
        if(fabs(f)<=32.*EPS*scale) {
            double hd=h[i]*d;
            double square=2.*next*(work[i]-elastic)-next*next*stretch-hd*hd;
            if(!(square>=0. && isfinite(square))) {atomicOr(error,4);return;}
            heat[i]=square/(R[i]+sqrt(R[i]*R[i]+square));
            defect[i]=f;
            return;
        }
        d-=f/slope;
    }
    atomicOr(error,8);
}

