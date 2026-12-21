// Interpolate spatial Cholesky components using the physical knot times.
extern "C" __global__ void build(const float *a,const float *b,float *out,int n,float w,float l,float r){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;
 int j=(i%128)*(n/128)+i/128;
 #pragma unroll
 for(int k=0;k<6;k++){
   float x=a[i*12+k],y=b[i*12+k];
   out[j*8+k]=x+(y-x)*w+a[i*12+k+6]*l+b[i*12+k+6]*r;
 }
 out[j*8+6]=0.f;out[j*8+7]=0.f;
}

struct Pending{Ray r;float path,error;int pixel;};
__device__ __noinline__ int fixedpath(Frame fr,V P,V d,float step,float px,float radius,
                          V &color,float &error,int first,int last,Pending &p){
 Ray r=p.r;float path=p.path;
 if(!first){
 float entry=enter(P,d,radius),cut=entry;
 int side=nextsheet3(0,P,d,cut);
 if(v72scene(0,mul3(P,H0),d,cut*H0,0.f,px,color))return 0;
 if(side&&v72scene(1,mul3(adv3(P,d,cut),H0),d,(entry-cut)*H0,cut*H0,px,color))return 0;
 if(entry>1.e5f){color=v72sky(side,d);return 0;}
 r=inward(adv3(P,d,entry),d,side);
 path=entry*H0;
 }
 Map3 m=forward3(r.q);
 float R=radial(m);
 for(int n=first;n<last;++n){
    RHS a=rhs(fr,r);
    if(!valid3(a.v)||!valid3(a.f)||!(a.norm>0.f&&isfinite(a.norm))||!(m.rho>0.f))return 2;
    if(R>=radius&&n){
       float u=(m.rho-D0)*(m.rx*a.v.x+m.ry*a.v.y)+m.Z*(m.ax*a.v.x+m.ay*a.v.y);
       if(u>0.f){
         if(straight3(r,a.v,m,path,px,color))return 0;
         m=forward3(r.q);R=radial(m);continue;
       }
    }
    error=fmaxf(error,fabsf(a.norm-1.f));
    float adapt=fminf(4.f,1.f+.76f*fmaxf(0.f,R-2.12f));
    float rate=fmaxf(pathrate(r.q,a.v),fmaxf(fabsf(a.v.y),1.7f*norm3(a.f)/norm3(r.p)));
    if(R<2.25f)rate=fmaxf(rate,1.65f*norm3(a.v));
    // In the final collapsing cells the raised velocity can become
    // very large even while the ordinary covector remains finite.
    if(step<.03f && R<2.5f){
        float v=norm3(a.v);
        rate=fmaxf(rate,1.65f*v*sqrtf(1.f+.35f*v*v));
        rate=fmaxf(rate,5.5f*norm3(a.f)/norm3(r.p));
    }
    float ds=step*adapt/rate;
    V oldq=r.q;
    RHS b=rhs(fr,advance3(r,a,.5f*ds));
    RHS c=rhs(fr,advance3(r,b,.5f*ds));
    RHS e=rhs(fr,advance3(r,c,ds));
    r.q=adv3(r.q,adv3(add3(a.v,e.v),add3(b.v,c.v),2.f),ds/6.f);
    r.p=adv3(r.p,adv3(add3(a.f,e.f),add3(b.f,c.f),2.f),ds/6.f);
    if(!valid3(r.q)||!valid3(r.p))return 3;
    m=forward3(r.q);float R1=radial(m);
    if((R1>NEAR0||R>NEAR0)&&near3(oldq,r.q,m,path,px,color,nullptr))return 0;
    R=R1;path+=H0*ds;
 }
 p.r=r;p.path=path;p.error=error;
 return 1;
}

extern "C" __global__ void frame(const float4 *grid,const float *x,const float *y,int nx,int ny,
 int w,int h,int base,int count,float step,float radius,int view,uchar4* out,float* diag,int first,int last,const Pending* tail,Pending* next,int* written){
 int id=blockIdx.x*blockDim.x+threadIdx.x;if(id>=count)return;
 Pending p={};
 if(first)p=tail[id+base];else p.pixel=id+base;
 int i=p.pixel%w,j=p.pixel/w;
 V f=view==0?vec(0.f,0.f,-1.f):(view==1?vec(.5f,-.70710678118655f,-.5f):vec(1.f,0.f,0.f));
 V P=mul3(f,-(view==0?4.48f:6.15f)/H0);
 V right=unit3(vec(-f.z,0.f,f.x));
 V up=vec(-f.y*right.z,f.x*right.z-f.z*right.x,f.y*right.x);
 float focal=(view==0?.716f:(view==1?1.10f:.99f))*h;
 V d=unit3(adv3(adv3(f,right,(i+.5f-w*.5f)/focal),up,(h*.5f-j-.5f)/focal));
 V color={};float error=p.error;
 int code=fixedpath({grid,x,y,nx,ny,128,0,false},P,d,step,.5f/focal,radius,color,error,first,last,p);
 if(code==1 && next){next[atomicAdd(written,1)]=p;return;}
 write3(out,p.pixel,v72paint::display(color),code);
 diag[p.pixel]=error;
}
