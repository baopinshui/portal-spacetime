// Mixed precision storage. Covariant shift, log lapse, Cholesky increments.
// s is the affine parameter. t is independent and can reverse direction.
struct __align__(16) Node{float v[10]; unsigned short h[10]; float pad;};
DEV float slope(unsigned short v){float r;asm("cvt.f32.f16 %0,%1;" : "=f"(r) : "h"(v));return r;}
struct Volume {
 const Node *u;
 const double *times;
 const float *x,*y;
 int nx,ny,nt;
};
struct Sample{
 float v[10];
 DEV G field(){
    G g={};g.tt=v[0];g.shift=vec(v[1],v[2],v[3]);
    g.s={v[4],v[5],v[6],v[7],v[8],v[9]};return g;
 }
};
struct Geo { V q,p; double t; float pt; };
struct Rate { V v,f; float w,h,norm; };
#define EACH(k) _Pragma("unroll") for(int k=0;k<10;k++)
DEV void sample4(const Volume &fr,V q,double t,G &g,G &gx,G &gy,G &gz,G &gt){
 int a=0,b=fr.nt-1;
 while(a+1<b){int m=(a+b)/2;if(fr.times[m]>t)b=m;else a=m;}
 float h=float(fr.times[b]-fr.times[a]),s=float(t-fr.times[a])/h;
 float s1=1.f-s, w=s*s*(3.f-2.f*s),u=h*s*s1*s1,v=-h*s*s*s1;
 float dw=6.f*s*s1/h,du=s1*(1.f-3.f*s),dv=s*(3.f*s-2.f);
 W4 x=knot(fr.x,fr.nx,q.x),y=knot(fr.y,fr.ny,q.y);
 float p=q.z/DZ0;int k0=__float2int_rd(p);
 W4 z=weights(k0,p-k0,DZ0,DZ0,DZ0);
 Sample f={},A={},B={},C={},T={};
 const int size=fr.nx*fr.ny*128;
 const Node* first=fr.u+a*size;
 #pragma unroll 1
 for(int iz=0;iz<4;iz++){
   int plane=((z.i+iz)&127)*fr.nx;
   #pragma unroll 1
   for(int ix=0;ix<4;ix++){
     const Node* left=first+(plane+x.i+ix)*fr.ny+y.i;
     float ax=x.w[ix]*z.w[iz],bx=x.d[ix]*z.w[iz],cx=x.w[ix]*z.d[iz];
     #pragma unroll 1
     for(int iy=0;iy<4;iy++){
       Node L=left[iy],R=left[iy+size];
       float a0=ax*y.w[iy],a1=bx*y.w[iy],a2=ax*y.d[iy],a3=cx*y.w[iy];
       EACH(k){
         float l=slope(L.h[k])*L.pad,r=slope(R.h[k])*R.pad;
         float d=R.v[k]-L.v[k],value=L.v[k]+(w*d+u*l+v*r);
         f.v[k]+=a0*value;A.v[k]+=a1*value;B.v[k]+=a2*value;C.v[k]+=a3*value;
         T.v[k]+=a0*(dw*d+du*l+dv*r);
       }
     }
   }
 }
 g=f.field();gx=A.field();gy=B.field();gz=C.field();gt=T.field();
}
// ADM_JETS
DEV float force4(const G &j,V u,V B,V v,V V0,float w,float aw){
 return dot3(v,dL72(j,u))+w*dot3(V0,sub3(j.shift,dL72(j,B)))-aw*aw*j.lapse;
}
__device__ __noinline__ Rate eval4(const Volume &fr,Geo r){
 G g={},gx={},gy={},gz={},gt={};
 float R[4][4]={},P[2][4][4]={};
 reference(r.q.x,r.q.y,D0,R,P);
 g.s={R[1][1],R[1][2],0.f,R[2][2],0.f,R[3][3]};
 gx.s={P[0][1][1],P[0][1][2],0.f,P[0][2][2],0.f,P[0][3][3]};
 gy.s={P[1][1][1],P[1][1][2],0.f,P[1][2][2],0.f,P[1][3][3]};
 g.tt=-1.f;
 sample72(fr,r.q,r.t,g,gx,gy,gz,gt);
 V u=adm72solve(g,r.p),B=adm72solve(g,g.shift);
 float aw=(dot3(B,u)-r.pt)/g.lapse,w=aw/g.lapse;
 V V0=adm72solveT(g,u),v=adm72solveT(g,adv3(u,B,-w));
 return {v,vec(force4(gx,u,B,v,V0,w,aw),force4(gy,u,B,v,V0,w,aw),force4(gz,u,B,v,V0,w,aw)),
  w,force4(gt,u,B,v,V0,w,aw),dot3(u,u)-aw*aw};
}
DEV Geo step4(Geo r,Rate a,float ds){
 return {adv3(r.q,a.v,ds),adv3(r.p,a.f,ds),r.t+double(a.w)*ds,r.pt+a.h*ds};
}
DEV Rate combine(Rate a,Rate b,float w){
 return {adv3(a.v,b.v,w),adv3(a.f,b.f,w),a.w+w*b.w,a.h+w*b.h,0};
}
DEV bool inside(const Volume &f,Geo r){
 return r.t>=f.times[0]&&r.t<=f.times[f.nt-1]&&
        r.q.x>=f.x[1]&&r.q.x<f.x[f.nx-2]&&r.q.y>=f.y[1]&&r.q.y<f.y[f.ny-2]
        &&valid3(r.q)&&valid3(r.p)&&isfinite(r.pt);
}
DEV int invalid(const Volume &f,Geo r){
 return r.t<f.times[0]?1:(r.t>f.times[f.nt-1]?2:3);
}
// The observer is at rest far outside the tube. Thus p_t=0 only
// at the pinhole. Carry p_t and the signed time advance through re-entry.
__device__ __noinline__ int propagate(const Volume &fr,V P,V d,double tau,float ds0,float px,
                 float radius,V &rgb,float4 &diag,int order){
 float entry=enter(P,d,radius),l=entry,path=0.f;
 int side=nextsheet3(0,P,d,l);
 if(v72scene(0,mul3(P,H0),d,l*H0,path,px,rgb))return 0;
 if(side&&v72scene(1,mul3(adv3(P,d,l),H0),d,(entry-l)*H0,l*H0,px,rgb))return 0;
 if(entry>1.e5f){rgb=v72sky(side,d);return 0;}
 Ray begin=inward(adv3(P,d,entry),d,side);
 Geo r={begin.q,begin.p,tau,0.f};
 path=entry*H0;
 Map3 m=forward3(r.q);
 float R=radial(m);
 for(int j=0;j<2500;++j){
    if(!inside(fr,r))return invalid(fr,r);
    Rate a=eval4(fr,r);
    if(!valid3(a.v)||!valid3(a.f)||!isfinite(a.norm)||!isfinite(a.w)||!isfinite(a.h))return 3;
    diag.x=fmaxf(diag.x,fabsf(a.norm-1.f));diag.y=fmaxf(diag.y,float(fabs(r.t-tau)));
    diag.z=fmaxf(diag.z,fabsf(a.w));diag.w=j+1;
    if(R>=radius && j){
       float u=(m.rho-D0)*(m.rx*a.v.x+m.ry*a.v.y)+m.Z*(m.ax*a.v.x+m.ay*a.v.y);
       if(u>0.f){
          V pos=position3(m,r.q),dir=unit3(forwardV(m,r.q,a.v));
          int s=bank3(r.q);
          float chord=reentry3(pos,dir,m.rho),cut=chord;
          int next=nextsheet3(s,pos,dir,cut);
          if(v72scene(s,mul3(pos,H0),dir,cut*H0,path,px,rgb))return 0;
          if(next!=s&&v72scene(next,mul3(adv3(pos,dir,cut),H0),dir,(chord-cut)*H0,path+cut*H0,px,rgb))return 0;
          if(chord>1.e5f){rgb=v72sky(next,dir);return 0;}
          float speed=sqrtf(1.f+r.pt*r.pt);
          Ray in=inward(adv3(pos,dir,chord),mul3(dir,speed),next);
          r={in.q,in.p,r.t-double(r.pt)*chord/speed,r.pt};
          m=forward3(r.q);R=radial(m);path+=chord*H0;
          continue;
       }
    }
    float rate=fmaxf(pathrate(r.q,a.v),fmaxf(fabsf(a.v.y),fmaxf(fabsf(a.w),
              .5f*(norm3(a.f)+fabsf(a.h))/sqrtf(dot3(r.p,r.p)+r.pt*r.pt))));
    float grow=fminf(4.8f,1.f+.95f*fmaxf(R-2.1f,0.f));
    float ds=ds0*grow/rate;
    Geo mid=step4(r,a,.5f*ds);
    if(!inside(fr,mid))return invalid(fr,mid);
    Rate b=eval4(fr,mid);
    Geo old=r;
    if(order==3){
       Geo end=step4(r,combine(a,b,-2.f),-ds);
       if(!inside(fr,end))return invalid(fr,end);
       Rate c=eval4(fr,end);
       r=step4(r,combine(combine(a,b,4.f),c,1.f),ds/6.f);
    }else r=step4(r,b,ds);
    if(!inside(fr,r))return invalid(fr,r);
    m=forward3(r.q);float nextR=radial(m);
    if((nextR>NEAR0||R>NEAR0)&&near3(old.q,r.q,m,path,px,rgb,nullptr))return 0;
    R=nextR;path+=ds*H0;
 }
 return 4;
}
extern "C" __global__ void draw(const Node *u,const double *times,const float *x,const float *y,
 int nx,int ny,int nt,int w,int h,int start,int count,double tau,float step,float radius,int order,uchar4* out,float4 *info){
 int id=blockIdx.x*blockDim.x+threadIdx.x;if(id>=count)return;
 int i=(id+start)%w,j=(id+start)/w;
 V P=mul3(vec(.24f,.145f,4.48f),1.f/H0);
 V f=unit3(vec(-.31f,-.194f,-4.48f)),right=unit3(vec(-f.z,0.f,f.x));
 V up=vec(-f.y*right.z,f.x*right.z-f.z*right.x,f.y*right.x);
 float focal=.753f*h;
 V d=unit3(adv3(adv3(f,right,(i+.5f-w*.5f)/focal),up,(h*.5f-j-.5f)/focal));
 V color={};float4 diag={};
 int code=propagate({u,times,x,y,nx,ny,nt},P,d,tau,step,.5f/focal,radius,color,diag,order);
 if(code){
    float mark=((i+j)%13<2)?.036f:0.f;
    color=code==1?vec(.010f+mark,.015f+mark,.028f+mark):
          (code==2?vec(.029f+mark,.018f+mark,.043f+mark):vec(.005f,.005f,.006f));
 }
 write3(out,id,v72paint::display(color),code);info[id]=diag;
}
