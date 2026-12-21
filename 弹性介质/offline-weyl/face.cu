// Positive normal coordinate runs from A to B. All lengths in m, times in s.
// q.w is the transported natural unit in the g0 gauge, not a fourth space axis.
// p is gamma*v in the time-slice tetrad. a is dp/dtau from the material.
// The Python source prepends core.h and steel_law.h and defines LAW, N and geometry.
constexpr double C2=299792458.*299792458.;
constexpr int width=N+1, fullnodes=width*width*width;
constexpr int nodes=WEDGE?width*(N/2+1)*(N/2+2)/2:fullnodes, ne=6*N*N*N/(WEDGE?8:1);
constexpr double dx=SIDE/N, vol=dx*dx*dx/6., ell=dx*.7071067811865475244;
HD double invGamma(double4 p){
    return 1./sqrt(1.+(p.x*p.x+p.y*p.y+p.z*p.z)/C2);
}
HD double4 halfkick(double4 p,double4 acc,double dt){
    p.x+=.5*dt*acc.x;p.y+=.5*dt*acc.y;p.z+=.5*dt*acc.z;return p;
}
// W=1-w_+, D=dW/ds. Constant exterior continuations are exact.
HD void profile(double s,double& W,double& D){
    if(s<=-A){W=1.;D=0.;return;}
    if(s>= A){W=0.;D=0.;return;}
    double u=.5*(1.-s/A);
    W=u*u*u*(10.+u*(-15.+6.*u)); D=-15.*u*u*(1.-u)*(1.-u)/A;
}
HD double ramp(double x){
    if(x<=0)return 1.;if(x>=1.)return .5;
    if(x>.5){x=1.-x;return .5+.5*x*x*x*x*(35.+x*(-84.+x*(70.-20.*x)));}
    return 1.-.5*x*x*x*x*(35.+x*(-84.+x*(70.-20.*x)));
}
// g = (lambda_A,tA,Delta log lambda_A,tail_time,step,tau,dt,front_time).
// The last point of the initial rear face triggers the end, including after damage.
// Before its first entry the trailing point is in flat A. Two explicit quadrature
// stages account for the motion of the entrance and the clock d t_A=lambda d tau.
extern "C" __global__ void clockStep(const double4* q,const double4* p,const double4* acc,
        const double* old,double* g,double dt,const int* bad){
    if(*bad)return;
    __shared__ double mins[256];
    double l=old[0],ln=l,da=dt*l,tail_time=old[3];
    if(tail_time<0 && old[5]>=FRONT-1.e-13){
        for(int stage=0;stage<2;stage++){
            double zmin=1.e100;
            for(int k=threadIdx.x;k<nodes/width;k+=256){
                int i=width*k;
                double4 v=halfkick(p[i],acc[i],dt);
                zmin=fmin(zmin,q[i].z*l+da*v.z*invGamma(v));
            }
            mins[threadIdx.x]=zmin;__syncthreads();
            for(int stride=128;stride;stride/=2){
                if(threadIdx.x<stride)mins[threadIdx.x]=fmin(mins[threadIdx.x],mins[threadIdx.x+stride]);
                __syncthreads();
            }
            ln=fmin(l,ramp((mins[0]+A+SIDE)/(SIDE+.5*A)));
            if(stage==1&&mins[0]>=-.5*A)tail_time=old[5]+dt;
            da=.5*dt*(l+ln);__syncthreads();
        }
    }
    if(!threadIdx.x){
        g[0]=ln;g[1]=old[1]+da;g[2]=log(ln/l);
        g[3]=tail_time;
        g[4]=old[4]+1;g[5]=old[5]+dt;g[6]=dt;g[7]=FRONT;
    }
}
HD unsigned bucket(int i,int j,int k,int mask){
    return (unsigned(i)*73856093u^unsigned(j)*19349663u^unsigned(k)*83492791u)&unsigned(mask);
}
constexpr double cellsize=1.6*dx;
extern "C" __global__ void driftStep(const double4* q,const double4* p,const double4* acc,
      const double* g,double4* qn,double4* ph,int* head,int* next,int mask,int* bad){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    if(i>=nodes||*bad)return;
    double dt=g[6],dl=g[2]; double4 x=q[i],v=halfkick(p[i],acc[i],dt);
    double ig=invGamma(v);
    if(dl==0.){
        x.x+=v.x*dt*ig;x.y+=v.y*dt*ig;x.z+=v.z*dt*ig;
    }else{
        // Exponential midpoint for dq/dtau=v-Hq, db/dtau=-Hb.
        // dp_s/dtau=(partial_s H) q.p from the full torsion-free Weyl D.
        double W,D;profile(x.z,W,D);
        double mid=.5*dl*W, e=exp(-mid);
        double a=.5*dt*ig*(1.-mid*.5+mid*mid/6.);
        double mx=x.x*e+a*v.x,my=x.y*e+a*v.y,mz=x.z*e+a*v.z;
        double4 vm=v;vm.z+=.5*dl*D*(x.x*v.x+x.y*v.y+x.z*v.z);
        profile(mz,W,D);
        double z=dl*W;
        double u=dt*invGamma(vm);
        // Trapezoidal integral is identical to the A clock quadrature in the exterior.
        e=exp(-z);u*=.5*(1.+e);
        x.x=e*x.x+u*vm.x;x.y=e*x.y+u*vm.y;x.z=e*x.z+u*vm.z;x.w*=e;
        v.z+=dl*D*(mx*vm.x+my*vm.y+mz*vm.z);
    }
    if(!(isfinite(x.x+x.y+x.z+x.w)&&x.w>0.)){atomicOr(bad,1);return;}
    if(fabs(x.z)<=A && x.x*x.x+x.y*x.y>=R0*R0){atomicOr(bad,2);return;}
    qn[i]=x;ph[i]=v;
#if LAW!=0 && !WEDGE
    int cx=int(floor(x.x/cellsize)),cy=int(floor(x.y/cellsize)),cz=int(floor(x.z/cellsize));
    next[i]=atomicExch(head+bucket(cx,cy,cz,mask),i);
#endif
}
// Expand all contact partners, including neighbors across mirror planes. One
// unique hash entry per point of the original full grid, also on symmetry axes.
extern "C" __global__ void mirrorHash(const double4* q,const int4* transform,
                  double4* images,int* head,int* next,int mask,int* bad){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    if(i>=fullnodes||*bad)return;
    int4 tr=transform[i];double4 y=q[tr.x];
    double4 x=make_double4(tr.z*(tr.y?y.y:y.x),tr.w*(tr.y?y.x:y.y),y.z,y.w);
    images[i]=x;
    int cx=int(floor(x.x/cellsize)),cy=int(floor(x.y/cellsize)),cz=int(floor(x.z/cellsize));
    next[i]=atomicExch(head+bucket(cx,cy,cz,mask),i);
}
HD M inverse3(M a){
    M b;
    for(int i=0;i<3;i++)for(int j=0;j<3;j++){
        int k=(j+1)%3,l=(j+2)%3,m=(i+1)%3,n=(i+2)%3;
        b(i,j)=a(k,m)*a(l,n)-a(k,n)*a(l,m);
    }
    return scale(b,1./det3(a));
}
// Non-damaging SI solid from offline-solid/si/SI-model.txt. The Maxwell
// metric evolves in material clock time; Z=I is the initial relaxed state.
HD M softStress(M C,double J,const double* st,double* out,Material m,double dt,double& E){
    M Z=read9(st),Zi=inverse3(Z),I=eye(),Ci=inverse3(C);
    double Je=J/sqrt(det3(Z)),tr=trace(C),a=trace(mul(Zi,C));
    double d=(a-Je*Je)*.5;
    M rate=scale(sub(C,scale(Z,d)),1./m.relax);
    M Zn=add(Z,scale(rate,dt));write9(out,Zn);
    M R=mul(Zi,rate);
    out[13]=st[13]+dt*(.5*m.muv*m.relax/Je)*trace(mul(R,R));
    E=.5*(m.mu*(tr/J+J-4.)+m.muv*(a/Je+Je-4.));
    return add(scale(add(I,scale(Ci,.5*(J*J-tr))),m.mu/J),
               scale(add(Zi,scale(Ci,-d)),m.muv/Je)); // 2 dW/dC
}
extern "C" __global__ void elementStep(const double4* q,const int4* ids,const double* inv,
        const double* old,double* state,double* force,double* diag,Material m,
        const double* g,int* bad){
    int t=blockDim.x*blockIdx.x+threadIdx.x;
    if(t>=ne||*bad)return;
    const double* st=old+NS*t;double* out=state+NS*t;
    double* ff=force+12*t;double* d=diag+5*t;
    for(int j=0;j<NS;j++)out[j]=st[j];
    if(st[10]>=1.){
        for(int i=0;i<12;i++)ff[i]=0.;
        for(int j=0;j<5;j++)d[j]=0.;
        d[2]=1.;d[4]=st[9];
        return;
    }
    int4 ii=ids[t];double4 x=q[ii.x];int jj[3]={ii.y,ii.z,ii.w};
    M B;double unit=x.w;
    for(int j=0;j<3;j++){
        double4 y=q[jj[j]];unit+=y.w;
        B(0,j)=y.x-x.x;B(1,j)=y.y-x.y;B(2,j)=y.z-x.z;
    }
    unit*=.25;
    M G=read9(inv+9*t);
    M F=scale(mul(B,G),1./unit);
    double J=det3(F);
    if(!(isfinite(J)&&J>0.)){atomicOr(bad,4);return;}
    M C=mul(trans(F),F),S;double E=0,vm=0;
#if LAW==0
    S=softStress(C,J,st,out,m,g[6]/unit,E);
    if(!(det3(read9(out))>0.)){atomicOr(bad,8);return;}
    vm=sqrt(1.5*norm2(dev(mul(mul(F,S),trans(F)))));
#elif LAW==1
    Response r=constitutive(C,out,m,ell,g[6]/unit,true);
    if(!r.valid){atomicOr(bad,8);return;}
    S=scale(r.dWdC,2.);E=r.energy;vm=r.vm;
#else
    SteelResponse r=steel_trial(C,st,out,m,ell,true);
    if(!r.valid){atomicOr(bad,8);return;}
    S=scale(r.S,2.);E=r.stored;vm=r.vm;
#endif
    if(!(isfinite(E+vm+out[10]+out[13]+out[14]+norm2(S)))){
        atomicOr(bad,8);return;
    }
    // Gradient of V0*Psi(F_geom/unit, history) at fixed transported unit.
    M D=scale(mul(mul(F,S),trans(G)),-vol/unit);
    for(int j=0;j<3;j++){
        ff[j]=-D(j,0)-D(j,1)-D(j,2);
        for(int k=0;k<3;k++)ff[3*(k+1)+j]=D(j,k);
    }
    d[0]=J;d[1]=vm;d[2]=out[10];d[3]=E;d[4]=out[9];
}
// Fixed-order assembly. The variable-size pair penalty acts on the actual
// distance in the common chart, including fully disconnected mass points.
extern "C" __global__ void finishStep(const double4* q,double4* p,double4* acc,
        const int* ptr,const int* conn,const double* force,const double* invmass,
        Material m,const double* g,const int* head,const int* next,int mask,int* bad,
        const double4* images,const int* reps){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    if(i>=nodes||*bad)return;
    double4 f=make_double4(0.,0.,0.,0.);
    for(int k=ptr[i];k<ptr[i+1];k++){
        const double* ff=force+3*conn[k];f.x+=ff[0];f.y+=ff[1];f.z+=ff[2];
    }
#if LAW!=0
    double4 x=q[i];
    int src=WEDGE?reps[i]:i;
    int xi=src/(width*width)-N/2,yi=(src/width)%width-N/2;
    double share=(!WEDGE)?1.:(xi==0?.125:((yi==0||xi==yi)?.5:1.));
    int cx=int(floor(x.x/cellsize)),cy=int(floor(x.y/cellsize)),cz=int(floor(x.z/cellsize));
    double kc=.25*(m.bulk+4./3.*(m.mu+m.muv))*dx;
    for(int a=cx-1;a<=cx+1;a++)for(int b=cy-1;b<=cy+1;b++)for(int c=cz-1;c<=cz+1;c++){
        int j=head[bucket(a,b,c,mask)];
        for(;j>=0;j=next[j]){
            if(j==src)continue;
            double4 y=images[j];
            double u=.5*(x.w+y.w),diam=.8*dx*u;
            double X=x.x-y.x,Y=x.y-y.y,Z=x.z-y.z,l2=X*X+Y*Y+Z*Z;
            if(l2>=diam*diam)continue;
            if(int(floor(y.x/cellsize))!=a||int(floor(y.y/cellsize))!=b||int(floor(y.z/cellsize))!=c)continue;
            if(l2==0.){atomicOr(bad,16);return;}
            double l=sqrt(l2),k=kc*share/(u*u),factor=k*(diam-l)/l;
            f.x+=factor*X;f.y+=factor*Y;f.z+=factor*Z;f.w+=.25*k*(diam-l)*(diam-l);
        }
    }
#if WEDGE
    if(xi==0){f.x=f.y=0.;}
    else if(yi==0)f.y=0.;
    else if(xi==yi)f.x=f.y=.5*(f.x+f.y);
#endif
#endif
    double im=invmass[i];f.x*=im;f.y*=im;f.z*=im;
    double4 v=halfkick(p[i],f,g[6]);
    if(!(v.x*v.x+v.y*v.y+v.z*v.z < C2*1.e-8)){atomicOr(bad,32);return;}
    p[i]=v;acc[i]=f;
}
