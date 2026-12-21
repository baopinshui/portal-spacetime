// Include after the shared FP64 contact geometry routines.
__device__ V add(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
__device__ double cubic(double a,double b,double c,double d,double t){
    return ((a*t+b)*t+c)*t+d;
}
__device__ int roots(double a,double b,double c,double d,double* out){
    double t1=1.,t2=1.;
    const double det=b*b-3.*a*c;
    if(det>0.){
        const double q=-b-copysign(sqrt(det),b);
        if(q!=0.&&c/q>0.&&c/q<1.)t1=c/q;
        if(a!=0.&&q/(3.*a)>0.&&q/(3.*a)<1.)t2=q/(3.*a);
        if(t1>t2){double z=t1;t1=t2;t2=z;}
    }
    int n=0;
    double lo=0.,flo=d;
    for(int segment=0;segment<3;segment++){
        double hi=segment==0?t1:segment==1?t2:1.;
        if(lo==hi)continue;
        double fhi=cubic(a,b,c,d,hi);
        if(flo==0.)out[n++]=lo;
        if(flo*fhi<0.){
            double L=lo,H=hi,z=lo-flo*((hi-lo)/(fhi-flo));
            for(int i=0;i<55;i++){
                double value=cubic(a,b,c,d,z),slope=(3.*a*z+2.*b)*z+c;
                if(value==0.)break;
                if(value*flo>0.)L=z;else H=z;
                if(slope!=0.){
                    double step=value/slope;
                    if(fabs(step)<1.e-15)break;
                    if(L<z-step && z-step<H){z-=step;continue;}
                }
                z=.5*(L+H);
                if(H-L<2.e-15)break;
            }
            out[n++]=z;
        }
        if(hi==1. && fhi==0.)out[n++]=1.;
        lo=hi;flo=fhi;
    }
    return n;
}
__device__ bool weights(V u,V v,V y,V n,double area,int kind,double* w){
    const double p=dot(cross(y,v),n)/area,q=dot(cross(u,y),n)/area;
    if(kind==2){
        if(fmin(fmin(p,1.-p),fmin(-q,1.+q))<-5.e-12)return false;
        w[0]=p-1.;w[1]=-p;w[2]=1.+q;w[3]=-q;
    }else{
        if(fmin(fmin(p,q),1.-p-q)<-5.e-12)return false;
        double s=1.-2.*kind;
        w[0]=(1.-p-q)*s;w[1]=p*s;w[2]=q*s;w[3]=-s;
    }
    return true;
}
// One thread per possible constraint. A deterministic host reduction
// keeps the original feature order across equal arrival times.
extern "C" __global__ void scan(const V* x,const V* vel,const I* items,
                       const V* axis,double dt,int n,double* out){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=n)return;
    const I* row=items+5*i;
    int a=row[0],b=row[1],c=row[2],d=row[3],kind=row[4];
    bool e=kind==2;
    V u=sub(x[b],x[a]),v=e?sub(x[d],x[c]):sub(x[c],x[a]),y=sub(x[e?c:d],x[a]);
    V du=mul(sub(vel[b],vel[a]),dt),dv=mul(e?sub(vel[d],vel[c]):sub(vel[c],vel[a]),dt);
    V dy=mul(sub(vel[e?c:d],vel[a]),dt);
    V z=cross(u,v);
    double area=sqrt(dot(z,z));
    double *dest=out+9*i;
    dest[0]=2.;
    if(area==0.)return;
    V normal=divv(z,area);
    double w[4];
    if(fabs(dot(normal,y))<=2.e-14 && weights(u,v,y,normal,area,kind,w)){
        double sign=dot(normal,axis[i])>=0.?1.:-1.;
        normal=mul(normal,sign);
        V rel=add(add(add(mul(vel[a],w[0]),mul(vel[b],w[1])),mul(vel[c],w[2])),mul(vel[d],w[3]));
        double linear=sign*dot(rel,add(cross(du,v),cross(u,dv)));
        double quad=sign*dot(rel,cross(du,dv)),f=1.;
        if(quad>0. && -2.*quad<linear && linear<0.)f=-.5*linear/quad;
        if(f*(linear+f*quad)<0.){
            V forward=mul(cross(add(u,mul(du,f)),add(v,mul(dv,f))),sign);
            double length=sqrt(dot(forward,forward));
            if(length>0. && dot(normal,forward)>0.)normal=divv(forward,length);
        }
        dest[0]=-1.;dest[1]=-dot(rel,normal);
    }else{
        double c0=dot(z,y),c1=dot(cross(du,v),y)+dot(cross(u,dv),y)+dot(z,dy);
        double c2=dot(cross(du,dv),y)+dot(cross(du,v),dy)+dot(cross(u,dv),dy);
        double c3=dot(cross(du,dv),dy),r[4];
        if(dt==0. || (c0==0. && c1==0. && c2==0. && c3==0.))return;
        int count=roots(c3,c2,c1,c0,r);
        for(int k=0;k<count;k++){
            double f=r[k];
            V A=add(u,mul(du,f)),B=add(v,mul(dv,f)),Y=add(y,mul(dy,f));
            V N=cross(A,B);
            double h=sqrt(dot(N,N));
            if(h==0.)continue;
            N=divv(N,h);
            if(!weights(A,B,Y,N,h,kind,w))continue;
            if(dot(N,axis[i])<0.)N=mul(N,-1.);
            double speed=0.;
            for(int l=0;l<4;l++)speed+=w[l]*dot(N,vel[row[l]]);
            if(f>0. && fabs(c0)>2.e-17*h && speed>0.){speed=-speed;N=mul(N,-1.);}
            if(speed< -2.e-13){dest[0]=f;normal=N;break;}
        }
        if(dest[0]>1.)return;
    }
    for(int k=0;k<4;k++)dest[2+k]=w[k];
    dest[6]=normal.x;dest[7]=normal.y;dest[8]=normal.z;
}
