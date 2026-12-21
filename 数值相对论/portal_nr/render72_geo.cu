// Integrate spatial covectors on a slice or along past-directed null rays.
// Coordinates are tau, x, y, z=D*phi. Scene distances are in h=0.60/pi.
#define DEV __device__ __forceinline__
#define PI0 3.14159265358979323846f
#define HALFPI0 1.57079632679489661923f
#define D0 10.471975511965978f
#define H0 .1909859317102744f
#define DZ0 .5140418958900708f
#ifndef LIMIT0
#define LIMIT0 8.55f
#endif
// The analytic straight-line continuation is exact for static r > pi/2.
// Keep a margin before the rotation axis even at the dynamic handoff.
#define STATIC_LIMIT0 2.8f
#define NEAR0 1.65f
#define LOOP4(i) _Pragma("unroll") for(int i=0;i<4;i++)
#define LOOP3(i) _Pragma("unroll") for(int i=0;i<3;i++)
using V=float3;
DEV V vec(float a,float b,float c){return make_float3(a,b,c);}
DEV V add3(V a,V b){return vec(a.x+b.x,a.y+b.y,a.z+b.z);}
DEV V sub3(V a,V b){return vec(a.x-b.x,a.y-b.y,a.z-b.z);}
DEV V mul3(V a,float s){return vec(a.x*s,a.y*s,a.z*s);}
DEV V adv3(V a,V b,float t){return vec(a.x+b.x*t,a.y+b.y*t,a.z+b.z*t);}
DEV float dot3(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
DEV V unit3(V a){return mul3(a,rsqrtf(dot3(a,a)));}
DEV float norm3(V a){return sqrtf(dot3(a,a));}
DEV float len2(float a,float b){return sqrtf(a*a+b*b);}
DEV bool valid3(V a){return isfinite(a.x)&&isfinite(a.y)&&isfinite(a.z);}
struct Ray{ V q,p; };
struct RHS{ V v,f; float norm; };
struct Sym{
 float xx,xy,xz,yy,yz,zz;
 DEV V apply(V p)const{
   return vec(xx*p.x+xy*p.y+xz*p.z,xy*p.x+yy*p.y+yz*p.z,xz*p.x+yz*p.y+zz*p.z);
 }
 DEV float form(V v)const{return dot3(v,apply(v));}
 DEV Sym inverse()const{
   Sym a={yy*zz-yz*yz,xz*yz-xy*zz,xy*yz-xz*yy,xx*zz-xz*xz,xz*xy-xx*yz,xx*yy-xy*xy};
   float det=xx*a.xx+xy*a.xy+xz*a.xz;
   float r=(det>0.f&&xx>0.f&&a.zz>0.f)?1.f/det:__int_as_float(0x7fffffff);
   return {a.xx*r,a.xy*r,a.xz*r,a.yy*r,a.yz*r,a.zz*r};
 }
};
struct G{
 Sym s;
#ifdef V72_ADM
 Sym L;
#if LIGHT
 float lapse;
#endif
#endif
#if LIGHT
 float tt; V shift;
#endif
 DEV float form(V v)const{
#if LIGHT
    return s.form(v)+tt-2.f*dot3(v,shift);
#else
    return s.form(v);
#endif
 }
};
// Common support: cardinal cubic in azimuth and cubic Hermite with
// nonuniform 3-point slopes in both meridians, as in adaptive_io.
struct W4{int i; float w[4],d[4];};
DEV W4 weights(int k,float t,float h,float l,float r){
 float a=t*(1.f-t),b=a*(1.f-t),c=a*t,u=(1.f-t)*(1.f-3.f*t),v=t*(3.f*t-2.f);
 float A=-h*h/(l*(l+h)),B=l/(l+h); // m0[0], m0[2]
 float C=-r/(r+h),E=h*h/(r*(r+h));
 float t2=t*t*(3.f-2.f*t),d2=6.f*a;
 W4 w; w.i=k-1;
 w.w[0]=b*A; w.w[3]=-c*E;
 w.w[1]=(1.f-t2)-(A+B)*b-c*C;
 w.w[2]=t2+b*B+c*(C+E);
 float ih=1.f/h;
 w.d[0]=u*A*ih; w.d[3]=v*E*ih;
 w.d[1]=(-d2-u*(A+B)+v*C)*ih;
 w.d[2]=(d2+u*B-v*(C+E))*ih;
 return w;
}
DEV W4 knot(const float *x,int n,float a){
 // The core itself is refined, sometimes on only one of the axes.
 // A nominal spacing and n/2 no longer identify the containing cell.
 int k=1,r=n-2;
 while(k+1<r){int m=(k+r)/2;if(x[m]>a)r=m;else k=m;}
 float h=x[k+1]-x[k];
 return weights(k,(a-x[k])/h,h,x[k]-x[k-1],x[k+2]-x[k+1]);
}
struct Frame {
 const float4* field;
 const float* x;
 const float* y;
 int nx,ny,nz,zbase;
 bool strictXY;
};
#if LIGHT
#define BANKS 3
#else
#define BANKS 2
#endif
struct Packet{float4 v[BANKS];};
#define LANES(i) _Pragma("unroll") for(int i=0;i<BANKS;i++)
DEV void put(Packet &p,const Packet &a,float t){
 LANES(i){
 p.v[i].x+=a.v[i].x*t;p.v[i].y+=a.v[i].y*t;
 p.v[i].z+=a.v[i].z*t;p.v[i].w+=a.v[i].w*t;
 }
}
DEV void applyG(G &r,const Packet &a){
 r.s.xx+=a.v[0].x;r.s.xy+=a.v[0].y;r.s.xz+=a.v[0].z;r.s.yy+=a.v[0].w;
 r.s.yz+=a.v[1].x;r.s.zz+=a.v[1].y;
#if LIGHT
 r.tt+=a.v[1].z;r.shift.x+=a.v[1].w;r.shift.y+=a.v[2].x;r.shift.z+=a.v[2].y;
#endif
}
DEV void sample3(const Frame &fr,V q,G &g,G &gx,G &gy,G &gz){
 if(!fr.field)return;
 if(q.x<fr.x[1]||q.x>=fr.x[fr.nx-2]||q.y<fr.y[1]||q.y>=fr.y[fr.ny-2]){
   if(fr.strictXY)g.s.xx=__int_as_float(0x7fffffff);
   return;
 }
 W4 x=knot(fr.x,fr.nx,q.x),y=knot(fr.y,fr.ny,q.y);
 float w=q.z/DZ0;int m=__float2int_rd(w);
 W4 z=weights(m,w-m,DZ0,DZ0,DZ0);
 Packet f={},a={},b={},c={};
 // Evaluate all four sums relative to the same nearby sample. Derivative
 // weights annihilate constants exactly, including for very small lapse
 // or a poorly conditioned spatial coframe.
 int iz0=(m-fr.zbase)&127;
 if(iz0>=fr.nz){g.s.xx=__int_as_float(0x7fffffff);return;}
 int base=((iz0*fr.nx+x.i+1)*fr.ny+y.i+1)*BANKS;
 Packet ref;
 LANES(l)ref.v[l]=fr.field[base+l];
 #pragma unroll 1
 for(int k=0;k<4;k++){
   int iz=(z.i+k-fr.zbase)&127;
   if(iz>=fr.nz){g.s.xx=__int_as_float(0x7fffffff);return;}
   Packet F={},A={},B={};
   #pragma unroll 1
   for(int i=0;i<4;i++){
     Packet t={},d={};
     int start=((iz*fr.nx+x.i+i)*fr.ny+y.i)*BANKS;
     LOOP4(j){
       Packet s;
       LANES(l) s.v[l]=fr.field[start+j*BANKS+l];
       put(s,ref,-1.f);
       put(t,s,y.w[j]);put(d,s,y.d[j]);
     }
     put(F,t,x.w[i]);put(A,t,x.d[i]);put(B,d,x.w[i]);
   }
   put(f,F,z.w[k]);put(a,A,z.w[k]);put(b,B,z.w[k]);put(c,F,z.d[k]);
 }
 put(f,ref,1.f);
 applyG(g,f);applyG(gx,a);applyG(gy,b);applyG(gz,c);
}
/*V72_ADM_SOURCE*/
// The unperturbed metric and its derivatives are analytic even when no
// numeric field is present. The generated reference routine is prepended.
DEV void metric(const Frame &fr,V q,G &g,G &gx,G &gy,G &gz){
 float R[4][4]={},P[2][4][4]={};
 reference(q.x,q.y,D0,R,P);
 g.s={R[1][1],R[1][2],0.f,R[2][2],0.f,R[3][3]};
 gx.s={P[0][1][1],P[0][1][2],0.f,P[0][2][2],0.f,P[0][3][3]};
 gy.s={P[1][1][1],P[1][1][2],0.f,P[1][2][2],0.f,P[1][3][3]};
#if LIGHT
 g.tt=-1.f;
#endif
#ifdef V72_ADM
 sample72(fr,q,g,gx,gy,gz);
#else
 sample3(fr,q,g,gx,gy,gz);
#endif
}
#ifdef V72_FACTOR_DIFF
DEV V dL72(const G &a,V x){
 return vec(a.L.xx*x.x,a.L.xy*x.x+a.L.yy*x.y,a.L.xz*x.x+a.L.yz*x.y+a.L.zz*x.z);
}
#if LIGHT
DEV float force72(const G &a,V u,V B,V v,V w,float E){
 return dot3(v,dL72(a,u))+dot3(w,sub3(dL72(a,B),a.shift))-E*a.lapse;
}
#else
DEV float force72(const G &a,V u,V v){return dot3(v,dL72(a,u));}
#endif
#endif
DEV RHS rhs(const Frame &fr,Ray r){
 if(!valid3(r.q)||!valid3(r.p)){
   float bad=__int_as_float(0x7fffffff);
   return {vec(bad,bad,bad),vec(bad,bad,bad),bad};
 }
 G g={},gx={},gy={},gz={}; metric(fr,r.q,g,gx,gy,gz);
#ifdef V72_ADM
 V u=adm72solve(g,r.p);
 float n=dot3(u,u);
#if LIGHT
 V B=adm72solve(g,g.shift);
 V v=adm72solveT(g,adv3(B,u,g.lapse*rsqrtf(n)));
#ifdef V72_FACTOR_DIFF
 V w=adm72solveT(g,u);
 float E=g.lapse*sqrtf(n);
 return {v,vec(force72(gx,u,B,v,w,E),force72(gy,u,B,v,w,E),force72(gz,u,B,v,w,E)),n};
#else
 float k=.5f*sqrtf(n)/g.lapse;
#endif
#else
 V v=adm72solveT(g,u);
#ifdef V72_FACTOR_DIFF
 return {v,vec(force72(gx,u,v),force72(gy,u,v),force72(gz,u,v)),n};
#else
 float k=.5f;
#endif
#endif
#else
 Sym inv=g.s.inverse(); V v=inv.apply(r.p);
 float n=dot3(r.p,v),k=.5f;
#if LIGHT
 V b=inv.apply(g.shift);
 float u=sqrtf((dot3(g.shift,b)-g.tt)/n);
 v=adv3(b,v,u); k=.5f/u;
#endif
#endif
#ifndef V72_FACTOR_DIFF
 return {v,mul3(vec(gx.form(v),gy.form(v),gz.form(v)),k),n};
#endif
}
DEV Ray advance3(Ray r,RHS h,float ds){
 return {adv3(r.q,h.v,ds),adv3(r.p,h.f,ds)};
}
DEV float pathrate(V q,V v){
 float b=fabsf(q.x);
 if(b<HALFPI0)b=HALFPI0-cosf(q.x);
 float Y=fabsf(q.y)<=HALFPI0?b:1.f;
 return fmaxf(.65f,fmaxf(fabsf(v.x),fmaxf(Y*fabsf(v.y),fabsf(v.z))));
}
struct Map3{float rho,Z,rx,ry,ax,ay;};
DEV Map3 forward3(V q){
 float x=q.x,y=q.y,ux=fabsf(x),s=copysignf(1.f,x),t=fabsf(y)-HALFPI0;
 if(t<=0.f){float c=cosf(y),d=sinf(y);return {D0+ux*c,x*d,s*c,-ux*d,d,x*c};}
 float st=copysignf(1.f,y),b,bx,H,Hx,Ht;
 if(ux<=HALFPI0){
   float c=cosf(x); b=HALFPI0-c;bx=sinf(x);
   H=b*bx;Hx=bx*bx+b*c;Ht=0.f;
 }else{
   b=ux; bx=s;
   float u=ux-HALFPI0,d=u*u/(u*u+t*t),e=t*t/(u*u+t*t);
   H=x-s*.5f*HALFPI0*u*u*e;Hx=1.f-HALFPI0*u*e*e;Ht=-s*HALFPI0*t*d*d;
 }
 float r=rsqrtf(1.f+4.f*t*t),g=t*r,gt=r*r*r;
 float A=x-.5f*H*g*g,B=t+(b-1.f)*g;
 return {D0-B,st*A,-bx*g,-st*(1.f+(b-1.f)*gt),st*(1.f-.5f*Hx*g*g),-.5f*Ht*g*g-H*g*gt};
}
DEV float radial(Map3 m){return len2(m.rho-D0,m.Z);}
DEV V position3(Map3 m,V q){
 float u=q.z/D0;return vec(m.rho*cosf(u),m.rho*sinf(u),m.Z);
}
DEV V forwardV(Map3 m,V q,V v){
 float u=q.z/D0,c=cosf(u),s=sinf(u);
 float a=m.rx*v.x+m.ry*v.y,b=m.rho*v.z/D0;
 return vec(c*a-s*b,s*a+c*b,m.ax*v.x+m.ay*v.y);
}
DEV V pull3(Map3 m,float c,float s,V v){
 float a=c*v.x+s*v.y,b=c*v.y-s*v.x;
 return vec(m.rx*a+m.ax*v.z,m.ry*a+m.ay*v.z,b*m.rho/D0);
}
DEV Ray inward(V p,V d,int sheet){
 float rho=len2(p.x,p.y),dr=rho-D0,ss=sheet?-1.f:1.f;
 V q=vec(ss*len2(dr,p.z),atan2f(ss*p.z,dr),D0*atan2f(p.y,p.x));
 if(dr<0.f){
   float A=fabsf(p.z),B=-dr,u=A,t=B;
   if(A>HALFPI0){
     float dl=A-HALFPI0;
     u=HALFPI0+2.f*dl/(1.f+sqrtf(1.f+.25f*HALFPI0*dl));
   }
   if(B<=1.5f*A&&A<=27.f)u=A;
   float basis0=u>HALFPI0?u:HALFPI0-cosf(u);
   t=basis0>1.f ? fmaxf(B/basis0,B-.5f*(basis0-1.f)) : B;
   #pragma unroll 1
   for(int i=0;i<7;i++){
     Map3 m=forward3(vec(u,HALFPI0+t,0.f));
     float J=m.rx*m.ay-m.ax*m.ry;
     float du=((rho-m.rho)*m.ay-m.ry*(A-m.Z))/J;
     float dt=(m.rx*(A-m.Z)-m.ax*(rho-m.rho))/J;
     u+=du;t+=dt;
   }
   q.x=ss*u; q.y=copysignf(HALFPI0+t,p.z*ss);
 }
 return {q,pull3(forward3(q),p.x/rho,p.y/rho,d)};
}

// Continue along a straight line *outside* the tube in Cartesian space.
// One torus root is the starting point, so the next hit solves a cubic.
DEV float reentry3(V p,V d,float rho){
 float b=p.x*d.x+p.y*d.y;
 float u=dot3(p,d);
 if(rho>=D0 && b>=0.f)return 1.e6f;
 float Q=2.f*D0*rho,h=4.f*u/3.f;
 float a=4.f*u*u+2.f*Q-4.f*D0*D0*(1.f-d.z*d.z);
 // Factor out the outer normal derivative. The expanded expression
 // loses the small root at a grazing exit.
 float c=8.f*D0*((rho-D0)*b+rho*p.z*d.z);
 float w=h*h-a/3.f, v=h*(a*.5f-h*h)-.5f*c;
 if(w<=0.f||v*v>w*w*w)return 1.e6f;
 float m=sqrtf(w),t=atan2f(sqrtf(w*w*w-v*v),v)/3.f;
 float largest=2.f*m*cosf(t)-h,smallest=2.f*m*cosf(t+2.f*PI0/3.f)-h;
 if(!(largest>0.f&&smallest<0.f))return 1.e6f;
 float r=-c/(largest*smallest);
 return r>0.f?r:1.e6f;
}
DEV int bank3(V q){return q.x<0.f || (q.x==0.f&&q.y<0.f);}
DEV int nextsheet3(int sheet,V p,V d,float &dist){
 if(d.z==0.f||d.z*p.z>=0.f)return sheet;
 float t=-p.z/d.z;
 if(t>=dist)return sheet;
 V a=adv3(p,d,t);
 if(a.x*a.x+a.y*a.y>D0*D0)return sheet;
 dist=t;return 1-sheet;
}
__device__ __noinline__ bool straight3(Ray &r,V velocity,Map3 m,float &path,float pixel,V &rgb){
 V pos=position3(m,r.q), d=unit3(forwardV(m,r.q,velocity));
 int sheet=bank3(r.q);
 float s=reentry3(pos,d,m.rho);
 float first=s;
 int end=nextsheet3(sheet,pos,d,first);
 if(v72scene(sheet,mul3(pos,H0),d,first*H0,path,pixel,rgb))return true;
 if(end!=sheet){
   if(v72scene(end,mul3(adv3(pos,d,first),H0),d,(s-first)*H0,path+first*H0,pixel,rgb))return true;
 }
 if(s>1.e5f){rgb=v72sky(end,d);return true;}
 path+=s*H0;
 r=inward(adv3(pos,d,s),d,end);
 return false;
}
DEV Ray camera3(const float *cam,int ix,int iy){
 float u=(ix+.5f-cam[15])/cam[17],v=(cam[16]-iy-.5f)/cam[17];
 V s=unit3(vec(u,v,1.f));
 return {vec(cam[0],cam[1],cam[2]),vec(cam[3]+cam[6]*s.x+cam[7]*s.y+cam[8]*s.z,
             cam[4]+cam[9]*s.x+cam[10]*s.y+cam[11]*s.z,
             cam[5]+cam[12]*s.x+cam[13]*s.y+cam[14]*s.z)};
}
DEV bool near3(V oldq,V q,Map3 now,float path,float pixel,V &rgb,float *fraction){
 V pos=position3(forward3(oldq),oldq),delta=sub3(position3(now,q),pos);
 float len=norm3(delta);
 if(len==0.f)return false;
 float distance;
 if(!v72near(bank3(oldq),mul3(pos,H0),mul3(delta,1.f/len),H0*len,path,pixel,rgb,
              fraction?&distance:nullptr))return false;
 if(fraction)*fraction=distance/(H0*len);
 return true;
}
DEV unsigned char quant3(float x){return (unsigned char)__float2uint_rn(255.f*__saturatef(x));}
DEV void write3(uchar4 *out,int id,V color,int status){
 out[id]=make_uchar4(quant3(color.x),quant3(color.y),quant3(color.z),(unsigned char)status);
}
struct State3 {Ray r;float path;int status;};
#if !LIGHT
extern "C" __global__ void trace(const float4 *grid,const float *x,const float *y,int nx,int ny,
 const float *camera,int w,int h,float step,uchar4 *out,float *diag,State3* states,const float *shift){
 int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y*blockDim.y+threadIdx.y,id=j*w+i;
 if(i>=w||j>=h)return;
 if(states&&states[id].status)return;
 Ray r=states?states[id].r:camera3(camera,i,j);
 Frame fr={grid,x,y,nx,ny,128,0};
 float path=states?states[id].path:0.f;
 float pixel=.5f/camera[17];
 V color={};
 int status=1;
 float error=0.f;
 Map3 m=forward3(r.q);
 float R=radial(m);
 float traveled=0.f;
 int n=0;
 for(;n<MAX_TRACE;n++){
    RHS a=rhs(fr,r);
    if(!valid3(a.v)||!valid3(a.f)||!(a.norm>0.f&&isfinite(a.norm))||!(m.rho>0.f)){status=2;break;}
    if(R>=(grid?LIMIT0:STATIC_LIMIT0)){
       float u=(m.rho-D0)*(m.rx*a.v.x+m.ry*a.v.y)+m.Z*(m.ax*a.v.x+m.ay*a.v.y);
       if(u>0.f){
         if(straight3(r,a.v,m,path,pixel,color)){status=0;break;}
         m=forward3(r.q);R=radial(m);
         continue;
       }
    }
    error=fmaxf(error,fabsf(a.norm-1.f));
    float rad=fmaxf(fabsf(r.q.x),fabsf(r.q.y));
    float adapt=rad<2.3f?1.f:fminf(3.2f,1.f+.42f*(rad-2.3f));
    float rate=pathrate(r.q,a.v);
    // Resolve both meridional axes, even where y is a short proper
    // length, and the rotation of p in a highly anisotropic metric.
    if(grid)rate=fmaxf(rate,fmaxf(fabsf(a.v.y),.2f*norm3(a.f)/norm3(r.p)));
    float ds=step*adapt/rate;
    V oldq=r.q;
    RHS b=rhs(fr,advance3(r,a,.5f*ds));
#if ORDER3
    Ray trial={adv3(r.q,sub3(mul3(b.v,2.f),a.v),ds),adv3(r.p,sub3(mul3(b.f,2.f),a.f),ds)};
    RHS c=rhs(fr,trial);
    r.q=adv3(r.q,adv3(add3(a.v,c.v),b.v,4.f),ds/6.f);
    r.p=adv3(r.p,adv3(add3(a.f,c.f),b.f,4.f),ds/6.f);
#else
    r=advance3(r,b,ds);
#endif
    if(!valid3(r.q)||!valid3(r.p)){status=3;break;}
    m=forward3(r.q);float R1=radial(m);
    if((R1>NEAR0||R>NEAR0)&&near3(oldq,r.q,m,path,pixel,color,nullptr)){status=0;break;}
    R=R1;path+=H0*ds;traveled+=ds;
 }
 if(shift)color=v72paint::radiance(color,shift[id]);
 write3(out,id,v72paint::display(color),status);
 if(diag){diag[id]=error;diag[id+w*h]=(float)n;diag[id+2*w*h]=traveled;}
}
#endif
