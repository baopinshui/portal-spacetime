// Fixed-s Riemannian geodesics of the stationary four-chart atlas.
// 0 = periodic collar, 1/2 = inner/outer disk, 3 = shared exterior.
// All coordinates here are in metres, with the numerical azimuth basis.
#define ROT (2.f*PI0/6.30f)
#define GAMMA 1.1547005383792515f
#define EDGE 1.98f
struct Atlas{const float4* vol;const float* depth;const float4 *Z;};
struct Addr{int start,nx,ny,nz;float dx;};
DEV Addr layout(int k){
 if(k==0)return {0,60,60,168,.0375f};
 if(k==1)return {604800,109,109,19,.0375f};
 if(k==2)return {830539,109,109,19,.0375f};
 return {1056278,87,67,45,.099f};
}
DEV int modp(int k,int n){return k>=n?k-n:(k<0?k+n:k);}
DEV V index3(Addr g,int k,V q){
 V u=mul3(q,1.f/g.dx);
 if(k==0)return vec(u.x+29.5f,u.y+29.5f,u.z-168.f*floorf(u.z/168.f));
 if(k==3){
    // Reference outside the finite lateral box is translationally invariant.
    u.x=copysignf(fminf(fabsf(u.x),42.9999f),u.x);
    u.y=copysignf(fminf(fabsf(u.y),32.9999f),u.y);
 }
 return vec(u.x+(g.nx-1)*.5f,u.y+(g.ny-1)*.5f,u.z+(g.nz-1)*.5f);
}
DEV int loc(Addr g,int k,int x,int y,int z){
 if(k==0)z=modp(z,g.nz);
 if((unsigned)x>=g.nx||(unsigned)y>=g.ny||(unsigned)z>=g.nz)return -1;
 return g.start+(x*g.ny+y)*g.nz+z;
}
DEV float depth(Atlas at,int k,V q){
 Addr g=layout(k);V u=index3(g,k,q);
 int i=__float2int_rd(u.x),j=__float2int_rd(u.y),l=__float2int_rd(u.z);
 float a=u.x-i,b=u.y-j,c=u.z-l;
 float s=0.f;
 #pragma unroll
 for(int t=0;t<8;t++){
   int h=loc(g,k,i+(t>>2),j+((t>>1)&1),l+(t&1));
   s+=((t&4)?a:1.f-a)*((t&2)?b:1.f-b)*((t&1)?c:1.f-c)*(h<0?-2.f:at.depth[h]);
 }
 if(k==1||k==2)s=fminf(s,8.38f-fabsf(q.z)/g.dx);
 return s;
}
// Carry Cartesian covectors in the two flat-face charts and lab exterior.
// Integration of chart coordinates uses dZ/dq; the physical momentum
// equation only sees the metric in that basis, not coordinate stiffness.
DEV float4 lab(Atlas at,int k,V q){
 Addr g=layout(k);V u=index3(g,k,q);
 int i=__float2int_rd(u.x),j=__float2int_rd(u.y),l=__float2int_rd(u.z);
 float a=u.x-i,b=u.y-j,c=u.z-l;
 float4 z={};
 #pragma unroll
 for(int t=0;t<8;t++){
    int id=loc(g,k,i+(t>>2),j+((t>>1)&1),l+(t&1));
    if(id<0)return make_float4(0,0,0,0);
    float4 y=at.Z[id];
    float s=((t&4)?a:1.f-a)*((t&2)?b:1.f-b)*((t&1)?c:1.f-c);
    z.x+=s*y.x;z.y+=s*y.y;z.z+=s*y.z;z.w+=s*y.w;
 }
 return z;
}
DEV V pullZ(V p,float4 b){return vec(p.x+p.z*b.x,p.y+p.z*b.y,p.z*b.z);}
DEV V pushZ(V p,float4 b){float z=p.z/b.z;return vec(p.x-z*b.x,p.y-z*b.y,z);}
DEV float gap(float y,float &wy){
 float z=(fabsf(y)-.43f)/1.24f;
 if(z<=0.f||z>=1.f){wy=0.f;return z>=1.f?.3f:.127f;}
 float x=fminf(z,1.f-z);
 float q=fminf(1.f,x/.32f);
 float v=(x<.32f?.32f*q*q*q*q*(2.5f+q*(q-3.f)):x-.16f)/.68f;
 wy=copysignf((.173f/(1.24f*.68f))*q*q*q*(10.f+q*(6.f*q-15.f)),y);
 return .127f+.173f*(z<.5f?v:1.f-v);
}
DEV float s_of_w(float w,float p,float& sw,float& sp){
 float d=HALFPI0-w,b=HALFPI0-sinf(d),c=cosf(d)/b,A=c-1.f/w;
 float pp=p*p,dd=d*d,j=pp+dd;
 float a=pp/j,h=dd/j,F=.5f*pp*h;
 sw=1.f+(sinf(d)/b-A*(c+1.f/w))*F-A*d*a*a;
 sp=A*p*h*h;
 return w+A*F;
}
DEV Map3 meridian(V q){
 V t=mul3(q,1.f/H0);
 if(fabsf(t.y)>=HALFPI0||fabsf(t.x)>=HALFPI0)return forward3(t);
 float b=HALFPI0-cosf(t.x),p=b*cosf(t.y);
 float dx=sinf(t.x)*cosf(t.y),dy=-b*sinf(t.y);
 float sx=copysignf(1.f,t.x),st=copysignf(1.f,t.y);
 float w=fabsf(t.x),sw,sp;
 #pragma unroll 1
 for(int i=0;i<5;i++){
   float f=s_of_w(w,p,sw,sp);
   w+=(fabsf(t.x)-f)/sw;
 }
 s_of_w(w,p,sw,sp);
 float u=sx*st*sqrtf((w+p)*(w-p));
 return {D0+p,u,dx,dy,(w*(sx-sp*dx)/sw-p*dx)/u,(-w*sp*dy/sw-p*dy)/u};
}
DEV V atRim(float x,float y,float z,float side){
 float rho=len2(x,y),dr=(rho-2.f)/H0,A=fabsf(z)/H0;
 float w=len2(dr,A),b=atan2f(side*z/H0,dr);
 if(dr<0.f){
   float u=A,t=-dr;
   #pragma unroll 1
   for(int i=0;i<5;i++){
      Map3 m=forward3(vec(u,HALFPI0+t,0.f));
      float r=D0+dr-m.rho,h=A-m.Z,J=m.rx*m.ay-m.ax*m.ry;
      u+=(r*m.ay-m.ry*h)/J;
      t+=(m.rx*h-m.ax*r)/J;
   }
   w=u;b=copysignf(HALFPI0+t,side*z);
 }else if(w<HALFPI0){
   if(fabsf(z)<=.009f)return vec(10.f,0.f,0.f);
   float sw,sp;
   w=s_of_w(w,dr,sw,sp);
   b=copysignf(acosf(dr/(HALFPI0-cosf(w))),side*z);
 }
 return vec(side*w*H0,b*H0,atan2f(y,x)/ROT);
}
DEV bool world(int k,Ray r,Ray &ext,float &source){
 if(k==3){ext=r;source=0.f;return true;}
 V q=r.q,p=r.p;
 if(k==0){
   Map3 m=meridian(q);
   float c=cosf(q.z*ROT),s=sinf(q.z*ROT),rho=m.rho*H0;
   float J=m.rx*m.ay-m.ry*m.ax;
   float a=(m.ay*p.x-m.ax*p.y)/J,t=p.z/(rho*ROT);
   p=vec(c*a-s*t,s*a+c*t,(m.rx*p.y-m.ry*p.x)/J);
   source=copysignf(1.f,q.x);
   q=vec(rho*c,rho*s,H0*m.Z);
 }else source=(k==2?1.f:-1.f)*copysignf(1.f,q.z);
 float slope;
 q.x+=source;q.z+=source*gap(q.y,slope);
 p.y-=source*slope*p.z;
 ext={q,p};return valid3(q)&&valid3(p);
}
// Store the six Cholesky entries and their first differences on the common slice.
extern "C" __global__ void pack(const float *a,const float *b,int n,float w,float* out){
 int i=threadIdx.x+blockIdx.x*blockDim.x;if(i>=n)return;
 float t[6];
 #pragma unroll
 for(int j=0;j<6;j++)t[j]=(1.f-w)*a[i*6+j]+w*b[i*6+j];
 float x=sqrtf(t[0]),u=t[1]/x,v=t[2]/x,y=sqrtf(t[3]-u*u),l=(t[4]-u*v)/y,z=sqrtf(t[5]-v*v-l*l);
 float p[6]={x,u,v,y,l,z};
 #pragma unroll
 for(int j=0;j<6;j++)out[i*6+j]=p[j];
}
extern "C" __global__ void slopes(const float *v,const int* nbr,const int* src,int n,float4* out){
 int i=threadIdx.x+blockIdx.x*blockDim.x;if(i>=n)return;
 int m=src[4*i],k=6*m;
 #pragma unroll
 for(int j=0;j<6;j++){
    float x=v[k+j],d[3];
    #pragma unroll
    for(int r=0;r<3;r++){
       int a=nbr[k+2*r],b=nbr[k+2*r+1];
       d[r]=(v[6*b+j]-v[6*a+j])*(a!=m&&b!=m?.5f:1.f);
       x+=src[4*i+r+1]*d[r];
    }
    out[i*6+j]=make_float4(x,d[0],d[1],d[2]);
 }
}
DEV float4 bw(float t,int j){
 float u=j?t:1.f-t,s=j?1.f:-1.f,x=1.f-u;
 return make_float4(u*u*(3.f-2.f*u),-s*u*u*x,s*6.f*u*x,u*(3.f*u-2.f));
}
DEV float4 prod(float a,float b,float c,float d,float e,float f){
 return make_float4(a*c*e,b*c*e,a*d*e,a*c*f);
}
DEV float inner(float4 a,float4 b){return a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w;}
// Take the same physical direction across an overlap. Align orthonormal
// coframes with dX and then dY; the last orientation is fixed by dZ.
// For identical tensors this is exactly inverse-transpose transport.
// Record the discrepancy of the independently interpolated coordinate jets.
struct Basis{
 float l[6];
 V x,y,z;
 DEV V solve(V p)const{
   float a=p.x/l[0],b=(p.y-a*l[1])/l[3];
   return vec(a,b,(p.z-l[2]*a-l[4]*b)/l[5]);
 }
 DEV V read(V p)const{
   V u=solve(p);return vec(dot3(x,u),dot3(y,u),dot3(z,u));
 }
 DEV V write(V p)const{
   V u=adv3(adv3(mul3(x,p.x),y,p.y),z,p.z);
   return vec(l[0]*u.x,l[1]*u.x+l[3]*u.y,l[2]*u.x+l[4]*u.y+l[5]*u.z);
 }
};
DEV V cross3(V x,V y){return vec(x.y*y.z-x.z*y.y,x.z*y.x-x.x*y.z,x.x*y.y-x.y*y.x);}
__device__ __noinline__ Basis basis(Atlas a,int k,V q){
 Addr g=layout(k);V u=index3(g,k,q);
 int i=__float2int_rd(u.x),j=__float2int_rd(u.y),l=__float2int_rd(u.z);
 u=sub3(u,vec(i,j,l));
 Basis b={};
 #pragma unroll 1
 for(int t=0;t<8;t++){
   int h=t>>2,m=(t>>1)&1,n=t&1;
   int id=loc(g,k,i+h,j+m,l+n);
   if(id<0)return {};
   float4 x=bw(u.x,h),y=bw(u.y,m),z=bw(u.z,n);
   float4 C=prod(x.x,x.y,y.x,y.y,z.x,z.y);
   #pragma unroll
   for(int j=0;j<6;j++)b.l[j]+=inner(C,a.vol[6*id+j]);
 }
 V x=vec(1,0,0),y=vec(0,1,0);
 if(!k){
    Map3 m=meridian(q);
    float c=cosf(q.z*ROT),s=sinf(q.z*ROT);
    x=pull3(m,c,s,x);y=pull3(m,c,s,y);
    x.z*=2.f*ROT;y.z*=2.f*ROT;
 }
 b.x=unit3(b.solve(x));
 b.z=mul3(unit3(cross3(b.x,b.solve(y))),k?1.f:-1.f);
 b.y=mul3(cross3(b.z,b.x),k?1.f:-1.f);
 return b;
}
// The exterior is only an overlap coordinate here. Never cross a disk cut in it.
__device__ __noinline__ int transfer(Atlas a,int &k,Ray &r,float now,float &mismatch){
 Ray ext;float source;
 Ray native=r;
 if(k)native.p=pullZ(r.p,lab(a,k,r.q));
 if(!world(k,native,ext,source))return now>0.f?0:1;
 V P=ext.q;
 float slope,W=gap(P.y,slope);
 float best=now+.065f;
 int choice=k;
 V point=r.q;
 float host=0.f;
 if(k!=3){
   float d=depth(a,3,P);
   if(d>best){choice=3;best=d;point=P;}
 }
 #pragma unroll
 for(int j=0;j<2;j++){
   float side=j==0?1.f:-1.f;
   float x=P.x-side,y=P.y,z=P.z-side*W;
   float rad=len2(x,y);
   if(rad>2.59f||fabsf(z)>.58f)continue;
   if(source!=0.f&&side!=source&&side*z>0.f&&rad<2.f)continue;
   if(side*P.z<-.17f&&side*P.x<2.28f)continue;
   int bank=side*z>0.f?2:1;
   if(rad<1.991f&&(bank!=k||source!=side)){
     V b=vec(x,y,z);
     float d=depth(a,bank,b);
     if(d>best){choice=bank;point=b;host=side;best=d;}
   }
   if(rad>1.36f&&(k!=0||side!=source)){
     V b=atRim(x,y,z,side);
     if(valid3(b)){
       float d=depth(a,0,b);
       if(d>best){choice=0;point=b;host=side;best=d;}
     }
   }
 }
 if(choice==k&&(choice==3||host==source||host==0.f))return now>-1.68f?0:2;
 V p=ext.p;
 p.y+=host*slope*p.z;
 if(choice==0){
   Map3 m=meridian(point);
   p=pull3(m,cosf(point.z*ROT),sinf(point.z*ROT),p);
   p.z*=2.f*ROT;
 }
 if(choice)p=k?r.p:pushZ(p,lab(a,choice,point));
 Basis from=basis(a,k,r.q),to=basis(a,choice,point);
 V physical=from.read(r.p),direct=to.read(p);
 mismatch=fmaxf(mismatch,norm3(sub3(physical,direct))/norm3(physical));
 p=to.write(physical);
 k=choice;r={point,p};
 return valid3(p)?0:3;
}

__device__ __noinline__ RHS deriv(Atlas a,int k,Ray r){
 Addr g=layout(k);V u=index3(g,k,r.q);
 int i=__float2int_rd(u.x),j=__float2int_rd(u.y),l=__float2int_rd(u.z);
 u=sub3(u,vec(i,j,l));
 float c[6]={},x[6]={},y[6]={},z[6]={};
 #pragma unroll 1
 for(int t=0;t<8;t++){
   int h=t>>2,m=(t>>1)&1,n=t&1;
   int id=loc(g,k,i+h,j+m,l+n);
   if(id<0)return {vec(0,0,0),vec(0,0,0),-1.f};
   float4 f=bw(u.x,h),b=bw(u.y,m),d=bw(u.z,n);
   float4 C=prod(f.x,f.y,b.x,b.y,d.x,d.y);
   float4 X=prod(f.z,f.w,b.x,b.y,d.x,d.y);
   float4 Y=prod(f.x,f.y,b.z,b.w,d.x,d.y);
   float4 Z=prod(f.x,f.y,b.x,b.y,d.z,d.w);
   #pragma unroll
   for(int j=0;j<6;j++){
     float4 v=a.vol[6*id+j];
     c[j]+=inner(C,v);x[j]+=inner(X,v);y[j]+=inner(Y,v);z[j]+=inner(Z,v);
   }
 }
 if(!(c[0]>0.f&&c[3]>0.f&&c[5]>0.f))return {vec(0,0,0),vec(0,0,0),-2.f};
 V p=r.p,b,v;
 b.x=p.x/c[0];b.y=(p.y-c[1]*b.x)/c[3];b.z=(p.z-c[2]*b.x-c[4]*b.y)/c[5];
 v.z=b.z/c[5];v.y=(b.y-c[4]*v.z)/c[3];v.x=(b.x-c[1]*v.y-c[2]*v.z)/c[0];
 float kf[6]={b.x*v.x,b.x*v.y,b.x*v.z,b.y*v.y,b.y*v.z,b.z*v.z};
 V F={};
 #pragma unroll
 for(int i=0;i<6;i++)F=adv3(F,vec(x[i],y[i],z[i]),kf[i]);
 if(k==3){
   if(fabsf(r.q.x)>=4.257f)F.x=0.f;
   if(fabsf(r.q.y)>=3.267f)F.y=0.f;
 }
 if(k){
   float4 jac=lab(a,k,r.q);
   if(!(jac.z>0.f))return {vec(0,0,0),vec(0,0,0),-3.f};
   F=pushZ(F,jac);
   v.z=(v.z-jac.x*v.x-jac.y*v.y)/jac.z;
 }
 return {v,mul3(F,1.f/g.dx),dot3(b,b)};
}
DEV Ray stage(Ray r,RHS f,float h){return {adv3(r.q,f.v,h),adv3(r.p,f.f,h)};}
// Background objects share one outside. The checkerboard is a coordinate ruler.
namespace v72paint {
__device__ __noinline__ V floorD(V p,V d,float width){
 float u=p.x*1.36f+.5f,z=p.z*1.36f+.5f,a=width*1.36f;
 float edge=fminf(nearest(u),nearest(z));
 float f=check(u,z,a);
 V col=mix(v(.008f,.080f,.133f),v(.019f,.215f,.258f),f);
 float line=(1.f-smooth(.006f,.016f+a,edge))*(1.f-smooth(.045f,.44f,a));
 col=mix(col,v(.245f,.60f,.58f),.45f*line);
 float major=fminf(nearest((u-.5f)*.25f),nearest((z-.5f)*.25f));
 float g=(1.f-smooth(.0028f,.004f+.23f*a,major))*(1.f-smooth(.035f,.35f,.25f*a));
 float axis=fminf(fabsf(u-.5f),fabsf(z-.5f));
 col=mix(col,axis<.10f?v(.91f,.48f,.12f):v(.19f,.51f,.48f),.85f*g);
 return lit(col,v(0,1,0),d,.82f);
}
__device__ __noinline__ V distant(V p,V d,float path,float pixel){
 float best=1.e6f;V n={};
 int id=0;
 if(d.y<0.f&&p.y>-2.65f){best=(-2.65f-p.y)/d.y;id=1;}
 if(ball(p,d,v(1.41f,-.21f,-3.78f),.64f,best,n))id=2;
 if(ball(p,d,v(-1.4f,-1.33f,-3.0f),.4f,best,n))id=3;
 if(box(add(p,v(2.69f,1.33f,3.70f)),d,v(.35f,1.32f,.35f),best,n))id=4;
 if(ball(p,d,v(.63f,-1.86f,-2.46f),.67f,best,n))id=5;
 if(ball(p,d,v(2.59f,-1.73f,-2.36f),.49f,best,n))id=6;
 if(!id)return sky(0,d);
 V q=add(p,mul(d,best));float fp=(path+best)*pixel;
 if(id==1)return floorD(q,d,fp/fmaxf(.01f,fabsf(d.y)));
 if(id==5){
    float c=check(9.f*atan2f(n.z,n.x)/PI0,9.f*asinf(n.y)/PI0,fp*7.f);
    return lit(mix(v(.53f,.095f,.018f),v(1.12f,.6f,.08f),c),n,d,.19f);
 }
 if(id==6)return lit(v(.56f,.21f,.78f),n,d,.20f);
 if(id==3)return lit(v(.82f,.088f,.25f),n,d,.16f);
 if(id==2){
   float t=check(10.f*atan2f(n.z,n.x)/PI0,10.f*asinf(n.y)/PI0,fp*6.f);
   return lit(mix(v(.38f,.075f,.021f),v(1.15f,.43f,.101f),t),n,d,.18f);
 }
 return lit(mix(v(.12f,.066f,.246f),v(.405f,.3f,.676f),check(3.8f*(q.x+q.z),3.8f*q.y,fp*3.8f)),n,d,.68f);
}
}
DEV V outside(Atlas a,V q){return vec(q.x,q.y,fabsf(q.z)>=EDGE?q.z/GAMMA:lab(a,3,q).w);}
__device__ __noinline__ int shoot(Atlas a,Ray r,int k,float step,float pixel,float path,V &color,float &error,int &cnt,int &sw,float &mismatch){
 float ymin=-2.65f;
 for(cnt=0;cnt<3600;cnt++){
    if(!valid3(r.q)||!valid3(r.p))return 4;
    if(k==3){
       V q=r.q;
       if(q.y<=ymin){
          V p=outside(a,q),v=unit3(r.p);
          color=v72paint::floorD(p,v,path*pixel/fmaxf(.015f,fabsf(v.y)));return 0;
       }
       if((fabsf(q.z)>=EDGE&&q.z*r.p.z>0.f)||(q.y>=6.f&&r.p.y>0.f)||(fabsf(q.x)>=9.f&&q.x*r.p.x>0.f)){
          color=v72paint::distant(outside(a,q),unit3(r.p),path,pixel);return 0;
       }
    }
    float d=depth(a,k,r.q);
    if(d<1.48f){
       int old=k;
       int rc=transfer(a,k,r,d,mismatch);
       if(rc)return rc;
       if(k!=old)sw++;
    }
    RHS f=deriv(a,k,r);
    if(!(f.norm>0.f&&isfinite(f.norm)))return f.norm==-1.f?5:6;
    error=fmaxf(error,fabsf(f.norm-1.f));
    float h=layout(k).dx;
    float rate=fmaxf(fmaxf(fabsf(f.v.x),fabsf(f.v.y)),fabsf(f.v.z));
    rate=fmaxf(rate,2.f*h*norm3(f.f)/norm3(r.p));
    float dt=step*(k==0?.81f:1.f)*h/rate;
    Ray before=r;
    RHS b=deriv(a,k,stage(r,f,.5f*dt));
    if(!(b.norm>0.f))return 7;
#ifdef FOUR
    RHS c=deriv(a,k,stage(r,b,.5f*dt));
    RHS e=deriv(a,k,stage(r,c,dt));
    if(!(c.norm>0.f&&e.norm>0.f))return 8;
    r.q=adv3(r.q,adv3(add3(f.v,e.v),add3(b.v,c.v),2.f),dt/6.f);
    r.p=adv3(r.p,adv3(add3(f.f,e.f),add3(b.f,c.f),2.f),dt/6.f);
#else
    r=stage(r,b,dt);
#endif
    path+=dt;
    if(k==3&&r.q.y<=ymin&&before.q.y>ymin){
       V diff=sub3(r.q,before.q);
       r.q=adv3(before.q,diff,(ymin-before.q.y)/diff.y);
       r.q.y=ymin;
    }
 }
 return 9;
}
extern "C" __global__ void twin(const float4* vol,const float *dist,const float4 *Z,
 int W,int H,int base,int count,int view,float step,float radius,float zoom,float axial,
 uchar4* out,float* diag,float4* audit){
 int id=threadIdx.x+blockIdx.x*blockDim.x;if(id>=count)return;
 Atlas a={vol,dist,Z};
 int x=(id+base)%W,y=(id+base)/W;
 V f=view==0?vec(0,0,-1):(view==1?vec(.5f,-.70710678118655f,-.5f):vec(1,0,0));
 V right=unit3(vec(-f.z,0.f,f.x)),up=vec(-f.y*right.z,f.x*right.z-f.z*right.x,f.y*right.x);
 V eye=mul3(f,-radius);
 float focal=H*zoom;
 V d=unit3(adv3(adv3(f,right,(x+.5f-W*.5f)/focal),up,(H*.5f-y-.5f)/focal));
 float pixel=.5f/focal,path=0;
 V color={};float error=0.f;
 int rc=0,cnt=0,sw=0;float mismatch=0.f;
 if(view!=2&&d.z>=0.f)color=v72paint::distant(eye,d,0,pixel);
 else{
    if(view!=2)path=(EDGE/GAMMA-eye.z)/d.z;
    V q=adv3(eye,d,path);
    if(q.y<=-2.65f)color=v72paint::distant(eye,d,0,pixel);
    else{
       q.z*=GAMMA;
       if(view==2)q.z=axial;
       Ray r={q,d};
       rc=shoot(a,r,3,step,pixel,path,color,error,cnt,sw,mismatch);
    }
 }
 if(rc)color=vec(0,0,0);
 write3(out,id,v72paint::display(color),rc);
 diag[id]=error;
 audit[id]=make_float4(cnt,sw,mismatch,0);
}
