// The shared material, element law and specialization constants precede this file.
static_assert(sizeof(Node)==6*sizeof(double) && sizeof(Point)==10*sizeof(double));
static_assert(sizeof(Local)==4*12*sizeof(double));

extern "C" __global__ void elements(const int* ids,const V* grads,const Node* nodes,
    const Point* points,Point* rates,Local* local,double* energy,double* clearance,int* bad,int ne){
    int e=blockIdx.x*blockDim.x+threadIdx.x;
    if(e>=ne)return;
    Material par;
    par.eps=run_eps;
    if(!element_rhs<K>(ids+K*e,grads+K*e,nodes,points+K*e,rates+K*e,local[e],
                    energy[e],clearance[e],par,run_speed,run_radius))atomicExch(bad,1);
}

extern "C" __global__ void gather(const Node* nodes,Node* rates,const Local* local,
                                  const int* offsets,const int* corners,int* bad,int nv){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=nv)return;
    M mass{};
    V force{};
    for(int k=offsets[i];k<offsets[i+1];k++){
        int index=corners[k],j=index%K;
        const Local& el=local[index/K];
        mass=mass+el.mass[j];
        force=force+el.rhs[j];
    }
    if(!(mass(0,0)>0 && mass(0,0)*mass(1,1)>mass(0,1)*mass(1,0) && det(mass)>0)){
        atomicExch(bad,1);
        return;
    }
    rates[i]={nodes[i].v,inv(mass)*force};
}

extern "C" __global__ void stage(const double* original,const double* from,const double* rate,
                                 double* out,int size,double alpha,double dt){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<size)out[i]=original[i]+(from[i]-original[i]+rate[i]*dt)*alpha;
}

// A symmetric 3x3 eigensystem with fixed cyclic Jacobi sweeps. Rotations
// handle repeated roots directly and also give the axes of the material polar stretch.
__device__ void eigensystem(M a,V& eig,M& axes){
    axes=ident();
    for(int sweep=0;sweep<6;sweep++){
        for(int p=0;p<2;p++)for(int q=p+1;q<3;q++){
            double b=a(p,q);
            if(b==0)continue;
            double delta=a(q,q)-a(p,p), den=delta+copysign(hypot(delta,2*b),delta);
            double t=2*b/den, c=1/sqrt(1+t*t), s=t*c;
            a(p,p)-=t*b; a(q,q)+=t*b; a(p,q)=a(q,p)=0;
            int k=3-p-q;
            double x=a(k,p),y=a(k,q);
            a(k,p)=a(p,k)=c*x-s*y;
            a(k,q)=a(q,k)=s*x+c*y;
            for(int row=0;row<3;row++){
                x=axes(row,p);y=axes(row,q);
                axes(row,p)=c*x-s*y;axes(row,q)=s*x+c*y;
            }
        }
    }
    for(int j=0;j<3;j++)eig[j]=a(j,j);
}
__device__ void sort3(V& a){
    for(int p=0;p<2;p++)for(int q=p+1;q<3;q++)if(a[p]>a[q]){
        double x=a[p];a[p]=a[q];a[q]=x;
    }
}

extern "C" __global__ void fields(const int* ids,const V* grad,const Node* nodes,
    const Point* points,double* stress,V* stretches,double* peaks,double* speeds,int* bad,int ne,double rho){
    int e=blockIdx.x*blockDim.x+threadIdx.x;
    if(e>=ne)return;
    V q{},v{};M F{},Z{};
    if constexpr(K==3)F(1,1)=1;
    for(int j=0;j<K;j++){
        const Node& n=nodes[ids[K*e+j]];
        q=q+n.q*(1./K);v=v+n.v*(1./K);
        F=F+outer(n.q,grad[K*e+j]);
        Z=Z+points[K*e+j].Z*(1./K);
    }
    Metric g=metric(q,q[2]<=0,run_speed,run_radius,0,run_eps);
    V vel=v+g.beta, cov=tr(F)*vel;
    double l2=g.N*g.N-run_eps*dot(vel,vel);
    M C=tr(F)*F+outer(cov,cov)*(run_eps/l2);
    M axes;V lam;
    eigensystem(C,lam,axes);
    V stretch; M root{};
    for(int j=0;j<3;j++){
        stretch[j]=sqrt(lam[j]);
        V axis={{axes(0,j),axes(1,j),axes(2,j)}};
        root=root+outer(axis,axis)*stretch[j];
    }
    sort3(stretch);
    double J=stretch[0]*stretch[1]*stretch[2], Jz=sqrt(det(Z));
    M shear=ident()*.18+inv(Z)*(.10*Jz);
    double k=.5*((.18+.10/Jz)*J-trace(shear*C)/J);
    M sigma=(root*shear*root*(1/(J*J))+ident()*(k/J))*rho;
    eigensystem(sigma,lam,axes);sort3(lam);
    double peak=fabs(lam[2])>fabs(lam[0])?lam[2]:lam[0];
    double speed=sqrt(dot(vel,vel))/g.N;
    if(!(stretch[0]>0 && isfinite(stretch[2]) && isfinite(peak) && isfinite(speed))){
        atomicExch(bad,1);return;
    }
    double* o=stress+6*e;
    o[0]=sigma(0,0);o[1]=sigma(1,1);o[2]=sigma(2,2);
    o[3]=sigma(0,1);o[4]=sigma(0,2);o[5]=sigma(1,2);
    stretches[e]=stretch;peaks[e]=peak;speeds[e]=speed;
}
