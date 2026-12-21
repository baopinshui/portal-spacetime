// Implicit continuation after the Weyl ramp. Same tetrahedra, units, contact,
// local return mapping and transported histories as face.cu.
constexpr double skin=.35*dx;
// Build a Verlet list in the full reflected mesh, including distinct images
// of a node. A hash collision cannot create a duplicate contact.
extern "C" __global__ void partners(const double4* q,const double4* images,
        const int* reps,const int* head,const int* next,int mask,const int4* transform,
        int* size,int4* list,int capacity,int* maximum){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=nodes)return;
    double4 x=q[i];int count=0;
    int cx=int(floor(x.x/cellsize)),cy=int(floor(x.y/cellsize)),cz=int(floor(x.z/cellsize));
    // b<=2 throughout the stationary continuation, so diameter+skin < 2 cells.
    for(int a=cx-2;a<=cx+2;a++)for(int b=cy-2;b<=cy+2;b++)for(int c=cz-2;c<=cz+2;c++){
        for(int j=head[bucket(a,b,c,mask)];j>=0;j=next[j]){
            if(j==reps[i])continue;
            double4 y=images[j];double r=.4*dx*(x.w+y.w)+skin;
            double X=x.x-y.x,Y=x.y-y.y,Z=x.z-y.z;
            if(X*X+Y*Y+Z*Z>=r*r)continue;
            if(int(floor(y.x/cellsize))!=a||int(floor(y.y/cellsize))!=b||int(floor(y.z/cellsize))!=c)continue;
            if(count<capacity)list[(count*nodes)+i]=transform[j];count++;
        }
    }
    size[i]=count;atomicMax(maximum,count);
}
HD double4 reflected(double4 v,int4 tr){
    return make_double4(tr.z*(tr.y?v.y:v.x),tr.w*(tr.y?v.x:v.y),v.z,v.w);
}
HD double shareOf(int src){
    int x=src/(width*width)-N/2,y=src/width%width-N/2;
    return x==0?.125:((y==0||x==y)?.5:1.);
}
// The wedge stores the fraction shareOf of each physical nodal mass.
// Every image in the list contributes with its full mass and its own b.
HD double pairRate2(double kc,double unit,double imi,double imj){
    return kc*(imi+imj)/(unit*unit);
}
extern "C" __global__ void contactRates(const double4* q,const double4* p,const double4* acc,
    const double* im,const int* reps,const int* count,const int4* list,
    double dt,double kc,double reach,double* rates){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nodes)return;
    double4 x=q[i],v=p[i],a=acc[i];double ig=invGamma(v);
    double imi=im[i]*shareOf(reps[i]),rate2=0.,nearby=0.;
    for(int k=0;k<count[i];k++){
        int4 tr=list[k*nodes+i];int j=tr.x;
        double4 y=reflected(q[j],tr);
        double X=x.x-y.x,Y=x.y-y.y,Z=x.z-y.z;
        double u=.5*(x.w+y.w),gap=sqrt(X*X+Y*Y+Z*Z)-.8*dx*u;
        // Predict over the whole nominal interval, before the first contact.
        // Include a global displacement bound for velocity changes at impact.
        double omega2=pairRate2(kc,u,imi,im[j]*shareOf(reps[j]));
        if(gap<=reach)nearby=fmax(nearby,omega2);
        if(gap>0.){
            double4 w=reflected(p[j],tr),b=reflected(acc[j],tr);
            double jg=invGamma(w);
            double vx=v.x*ig-w.x*jg,vy=v.y*ig-w.y*jg,vz=v.z*ig-w.z*jg;
            double ax=a.x-b.x,ay=a.y-b.y,az=a.z-b.z;
            double travel=dt*(2.*sqrt(vx*vx+vy*vy+vz*vz)+dt*sqrt(ax*ax+ay*ay+az*az));
            if(gap>travel)continue;
        }
        rate2+=omega2;
    }
    rates[i]=sqrt(fmax(rate2,nearby));
}
HD void projectXY(int id,int n,double& x,double& y){
    int w=n+1,i=id/(w*w)-n/2,j=id/w%w-n/2;
    if(i==0)x=y=0.;
    else if(j==0)y=0.;
    else if(i==j)x=y=.5*(x+y);
}
constexpr double am=1./3, af=4./9, ga=.5+af-am, be=.25*(1.+af-am)*(1.+af-am);
// w=beta h^2 a_{n+1}. Use small increments as unknowns instead of
// subtracting two large translated coordinates in the residual.
extern "C" __global__ void trialPosition(const double4* q,const double4* p,
    const double4* alg,const double* w,double4* trial,double h,const double4* anchor,int* flags){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nodes)return;
    double4 x=q[i],u=p[i],a=alg[i];
    double t=(.5-be)*h;
    u.x+=t*a.x+w[3*i]/h;u.y+=t*a.y+w[3*i+1]/h;u.z+=t*a.z+w[3*i+2]/h;
    double v=h*invGamma(u);
    x.x+=v*u.x;x.y+=v*u.y;x.z+=v*u.z;
    if(!isfinite(x.x+x.y+x.z))atomicOr(flags,1);
    if(fabs(x.z)<=A && x.x*x.x+x.y*x.y>=R0*R0)atomicOr(flags,2);
    trial[i]=x;
    double4 b=anchor[i];double X=x.x-b.x,Y=x.y-b.y,Z=x.z-b.z;
    if(X*X+Y*Y+Z*Z>=.25*skin*skin)atomicOr(flags+1,1);
}
extern "C" __global__ void equilibrium(const double4* q,const int* ptr,const int* conn,
    const double* force,const double* im,Material m,const int* reps,const int* count,const int4* list,
    const double4* alg,const double4* phys,const double* w,double h,double4* acc,float* rhs,
    int* flags){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    unsigned mask=__ballot_sync(0xffffffff,i<nodes);
    if(i>=nodes)return;
    double4 f=make_double4(0.,0.,0.,0.);
    for(int k=ptr[i];k<ptr[i+1];k++){
        const double* ff=force+3*conn[k];f.x+=ff[0];f.y+=ff[1];f.z+=ff[2];
    }
    double4 x=q[i];
    int src=reps[i];
    double share=shareOf(src),rate2=0.;
    double kc=.25*(m.bulk+4./3.*(m.mu+m.muv))*dx;
    for(int n=0;n<count[i];n++){
        int4 tr=list[n*nodes+i];double4 y=reflected(q[tr.x],tr);
        double u=.5*(x.w+y.w),diam=.8*dx*u;
        double X=x.x-y.x,Y=x.y-y.y,Z=x.z-y.z,l2=X*X+Y*Y+Z*Z;
        if(l2>=diam*diam)continue;
        if(l2==0.){atomicOr(flags,16);continue;}
        rate2+=pairRate2(kc,u,im[i]*share,im[tr.x]*shareOf(reps[tr.x]));
        double l=sqrt(l2),k=kc*share/(u*u),factor=k*(diam-l)/l;
        f.x+=factor*X;f.y+=factor*Y;f.z+=factor*Z;f.w+=.25*k*(diam-l)*(diam-l);
    }
    if(rate2>0.)atomicMax((unsigned long long*)(flags+2),__double_as_longlong(rate2));
    projectXY(src,N,f.x,f.y);
    f.x*=im[i];f.y*=im[i];f.z*=im[i];acc[i]=f;
    double4 a=alg[i],b=phys[i];
    double t=be*h*h/(1.-am);
    double r[3]={t*((1.-af)*f.x+af*b.x-am*a.x)-w[3*i],
                 t*((1.-af)*f.y+af*b.y-am*a.y)-w[3*i+1],
                 t*((1.-af)*f.z+af*b.z-am*a.z)-w[3*i+2]};
    if(!isfinite(r[0]+r[1]+r[2]))atomicOr(flags,1);
    double e=0.;
    for(int j=0;j<3;j++){rhs[3*i+j]=float(r[j]/im[i]);e=fmax(e,fabs(r[j]));}
    for(int d=16;d;d/=2){
        double other=__shfl_down_sync(mask,e,d);
        if((threadIdx.x%32)+d<32 && (mask&(1u<<((threadIdx.x%32)+d))))e=fmax(e,other);
    }
    if(threadIdx.x%32==0)atomicMax((unsigned long long*)(flags+4),__double_as_longlong(e));
}
extern "C" __global__ void acceptStep(const double4* p,const double4* alg,
    const double* w,double h,double4* pn,double4* an,int* bad){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nodes)return;
    double scale=1./(be*h*h);double4 a=alg[i],u=p[i];
    double4 b=make_double4(scale*w[3*i],scale*w[3*i+1],scale*w[3*i+2],0.);
    u.x+=h*((1.-ga)*a.x+ga*b.x);u.y+=h*((1.-ga)*a.y+ga*b.y);u.z+=h*((1.-ga)*a.z+ga*b.z);
    if(!(u.x*u.x+u.y*u.y+u.z*u.z<C2*1.e-8))atomicOr(bad,32);
    pn[i]=u;an[i]=b;
}

// Frozen elastic tangent for the V cycle only. grad_x N = rows of Ds^-1
// includes local dilation and rotation. Residual always uses steel_trial.
extern "C" __global__ void elasticRows(const double4* q,const int4* ids,const double* state,
        Material m,const int* offsets,double* rows){
    int t=blockDim.x*blockIdx.x+threadIdx.x;if(t>=ne)return;
    double D=state[NS*t+10];if(D>=1.)return;
    int4 ii=ids[t];double4 x=q[ii.x];int jj[3]={ii.y,ii.z,ii.w};M B;
    for(int j=0;j<3;j++){
        double4 y=q[jj[j]];B(0,j)=y.x-x.x;B(1,j)=y.y-x.y;B(2,j)=y.z-x.z;
    }
    M H=inverse3(B);double g[4][3]={};
    for(int j=0;j<3;j++)for(int d=0;d<3;d++){g[j+1][d]=H(j,d);g[0][d]-=H(j,d);}
    double c=(1.-D)*vol,mu=m.mu*c,lam=(m.bulk-2.*m.mu/3.)*c;
    for(int a=0;a<4;a++)for(int b=0;b<4;b++){
        double dot=0;for(int j=0;j<3;j++)dot+=g[a][j]*g[b][j];
        double* block=rows+9*offsets[16*t+4*a+b];
        for(int i=0;i<3;i++)for(int j=0;j<3;j++)
            atomicAdd(block+3*i+j,mu*((i==j?dot:0.)+g[b][i]*g[a][j])+lam*g[a][i]*g[b][j]);
    }
}
// Galerkin P^T K P (each fine node has two half-weight parents, possibly identical).
extern "C" __global__ void coarsen(int count,const double* fine,const int4* map,double* coarse){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=count)return;
    int4 p=map[i/9];double a=.25*fine[i];int k=i%9;
    atomicAdd(coarse+9*p.x+k,a);atomicAdd(coarse+9*p.y+k,a);
    atomicAdd(coarse+9*p.z+k,a);atomicAdd(coarse+9*p.w+k,a);
}
extern "C" __global__ void invertBlocks(int nn,int n,const int* reps,const int* ptr,const int* col,
    const double* K,const double* mass,double kappa,float* rows,float* inv){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;
    M d{};
    for(int k=ptr[i];k<ptr[i+1];k++){
        M h=scale(read9(K+9*k),kappa);
        if(col[k]==i){for(int j=0;j<3;j++)h(j,j)+=mass[i];d=h;}
        for(int j=0;j<9;j++)rows[9*k+j]=float(h.a[j]);
    }
    M P=eye();
    for(int j=0;j<3;j++)projectXY(reps[i],n,P(0,j),P(1,j));
    M B=add(mul(mul(P,d),P),scale(sub(eye(),P),mass[i]));
    M Z=mul(mul(P,inverse3(B)),P);
    for(int j=0;j<9;j++)inv[9*i+j]=float(Z.a[j]);
}
extern "C" __global__ void relax(int nn,int n,const int* reps,const int* ptr,const int* col,
    const float* rows,const float* inv,const float* rhs,const float* u,float* out,int residual){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;
    float r[3]={rhs[3*i],rhs[3*i+1],rhs[3*i+2]};
    for(int k=ptr[i];k<ptr[i+1];k++){
        const float* b=u+3*col[k];
        for(int j=0;j<3;j++)for(int d=0;d<3;d++)r[j]-=rows[9*k+3*j+d]*b[d];
    }
    if(residual==1){
        double x=r[0],y=r[1];projectXY(reps[i],n,x,y);
        out[3*i]=float(x);out[3*i+1]=float(y);out[3*i+2]=r[2];return;
    }
    for(int j=0;j<3;j++){
        float s=0;for(int d=0;d<3;d++)s+=inv[9*i+3*j+d]*r[d];
        out[3*i+j]=u[3*i+j]+(residual==2?.96f:.55f)*s;
    }
}
extern "C" __global__ void restrictRows(int nn,const int* ptr,const int* fine,const float* r,float* rhs){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;
    float s[3]={};
    for(int k=ptr[i];k<ptr[i+1];k++)for(int j=0;j<3;j++)s[j]+=r[3*fine[k]+j];
    for(int j=0;j<3;j++)rhs[3*i+j]=.5f*s[j];
}
extern "C" __global__ void prolongRows(int nn,const int2* parent,const float* u,float* v){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nn)return;
    int2 p=parent[i];for(int j=0;j<3;j++)v[3*i+j]+=.5f*(u[3*p.x+j]+u[3*p.y+j]);
}

// Correct the V cycle for the rank-one normal stiffness of nearby contacts.
// Solve for changes in normal tractions by projected Jacobi sweeps with
// block-diagonal compliance. Each sweep sees the other contacts' motion,
// including distinct mirror partners pressing on a symmetry-plane node.
// Only a preconditioner: the endpoint always recomputes exact distances,
// projected forces and energy, and can activate or release any pair.
HD double3 compliance(const float* inv,int i,int src,double X,double Y,double Z){
    const float* a=inv+9*i;double f=shareOf(src);
    return make_double3(f*(a[0]*X+a[1]*Y+a[2]*Z),f*(a[3]*X+a[4]*Y+a[5]*Z),f*(a[6]*X+a[7]*Y+a[8]*Z));
}
extern "C" __global__ void contactCorrection(const double4* q,const int* reps,const int* count,
    const int4* list,const float* inv,const float* raw,const float* step,float* out,
    double kc,double* multipliers,int first){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nodes)return;
    double4 x=q[i];
    double a=step[3*i],b=step[3*i+1],c=step[3*i+2],da=0.,db=0.,dc=0.;
    for(int n=0;n<count[i];n++){
        int4 tr=list[n*nodes+i];int j=tr.x;
        double4 y=reflected(q[j],tr);
        double X=x.x-y.x,Y=x.y-y.y,Z=x.z-y.z,l=sqrt(X*X+Y*Y+Z*Z);
        double u=.5*(x.w+y.w),gap=.8*dx*u-l;
        X/=l;Y/=l;Z/=l;
        double jx=tr.z*step[3*j+tr.y],jy=tr.w*step[3*j+1-tr.y];
        double delta=X*(a-jx)+Y*(b-jy)+Z*(c-step[3*j+2]);
        int id=n*nodes+i;
        double prior=first?0.:multipliers[id];
        if(gap<=0.&&delta>=gap&&prior==0.){multipliers[id]=0.;continue;}
        double r=tr.y?Y*tr.w:X*tr.z,s=tr.y?X*tr.z:Y*tr.w;
        double3 di=compliance(inv,i,reps[i],X,Y,Z),dj=compliance(inv,j,reps[j],r,s,Z);
        double k=kc/(u*u),d=k*(X*di.x+Y*di.y+Z*di.z+r*dj.x+s*dj.y+Z*dj.z);
        double corr=fmax(-k*fmax(0.,gap),prior+.75*(k*(fmin(0.,gap)-delta)-prior)/(1.+d));
        multipliers[id]=corr;
        da+=corr*di.x;db+=corr*di.y;dc+=corr*di.z;
    }
    out[3*i]=float(raw[3*i]+da);out[3*i+1]=float(raw[3*i+1]+db);out[3*i+2]=float(raw[3*i+2]+dc);
}

// Six-vector multisecant history. Accumulate normal equations in FP64.
extern "C" __global__ void secantGram(const double* w,const float* step,double* wprev,double* sprev,
        double* df,double* sum,int slot,int size,double* gram){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    double f[7]={};
    if(i<3*nodes){
        double s=step[i];
        int at=slot*(3*nodes)+i;
        if(size){
            df[at]=s-sprev[i];sum[at]=w[i]-wprev[i]+df[at];
        }
        wprev[i]=w[i];sprev[i]=s;
        for(int k=0;k<size;k++)f[k]=df[k*(3*nodes)+i];
        f[size]=s;
    }
    for(int a=0;a<size;a++)for(int b=a;b<=size;b++){
        double val=f[a]*f[b];
        for(int d=16;d;d/=2)val+=__shfl_down_sync(0xffffffff,val,d);
        if((threadIdx.x&31)==0)atomicAdd(gram+a*7+b,val);
    }
}
extern "C" __global__ void secantUpdate(double* w,const float* step,const double* sum,int size,const double* coef){
    int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=3*nodes)return;
    double d=step[i];
    for(int j=0;j<size;j++)d-=coef[j]*sum[j*3*nodes+i];
    w[i]+=d;
}
