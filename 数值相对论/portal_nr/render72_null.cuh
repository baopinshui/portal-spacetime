// Past null Hamiltonian. State carries the three spatial covectors, and
// k^0=-sqrt(gamma^{ij} p_i p_j)/alpha follows from the mass shell. This
// keeps time as independent variable and retains arbitrary shift and lapse.
// For emitters at constant spatial coordinates the measured frequency
// is p_tau / sqrt(-g_tt), using the past covector. This function returns
// the two ingredients at one spacetime point, without renormalizing p.
__device__ __noinline__ float2 energy72(const Frame &fr,Ray r){
 G g={},gx={},gy={},gz={}; metric(fr,r.q,g,gx,gy,gz);
#ifdef V72_ADM
 V u=adm72solve(g,r.p),B=adm72solve(g,g.shift);
 float pt=g.lapse*norm3(u)+dot3(B,u);
#else
 Sym inv=g.s.inverse();
 float alpha2=inv.form(g.shift)-g.tt;
 float pt=sqrtf(alpha2*inv.form(r.p))+dot3(g.shift,inv.apply(r.p));
#endif
 return make_float2(pt,-g.tt);
}
DEV float ratio72(float2 e){
 if(!(e.y>0.f&&e.x>0.f))return __int_as_float(0x7fffffff);
 return sqrtf(e.y)/e.x;
}
// A fixed scene emitter can occur anywhere in the dynamic interval.
// Interpolate the completed RK path using the initial slope and the
// endpoint, then use the same position and covector on all three planes.
// No new geodesic step or iteration is required at the intersection.
__device__ __noinline__ float emit72(const Frame &A,const Frame &B,const Frame &C,
                                    Ray r0,Ray r,RHS a,float dt,float s,Ray &h){
 float t=1.f-s;
 h={adv3(adv3(r0.q,sub3(r.q,r0.q),s*s),a.v,dt*s*t),
    adv3(adv3(r0.p,sub3(r.p,r0.p),s*s),a.f,dt*s*t)};
 float2 x=energy72(A,h),y=energy72(B,h),z=energy72(C,h);
 float l=t*(1.f-2.f*s),m=4.f*s*t,n=s*(2.f*s-1.f);
 return ratio72(make_float2(l*x.x+m*y.x+n*z.x,l*x.y+m*y.y+n*z.y));
}
extern "C" __global__ void stepnull(const float4*start,const float4*mid,const float4*finish,
 const float *x,const float *y,int nx,int ny,int nz,int zbase,float delta,
 State3*states,uchar4 *out,float *shift,const float *camera,int w,int h,int initial,int final,int strictXY){
 int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y*blockDim.y+threadIdx.y;
 if(i>=w||j>=h)return;
 int id=(blockIdx.z*h+j)*w+i;
 if(!initial&&states[id].status)return;
 Ray r=initial?camera3(camera,i,j):states[id].r;
 float path=initial?0.f:states[id].path;
 Frame A={start,x,y,nx,ny,nz,zbase,strictXY!=0};
 Frame B={mid,x,y,nx,ny,nz,zbase,strictXY!=0};
 Frame C={finish,x,y,nx,ny,nz,zbase,strictXY!=0};
 Ray r0=r;
 RHS a={};
 if(delta>0.f){
   a=rhs(A,r);
   RHS b=rhs(B,advance3(r,a,.5f*delta));
   Ray trial={adv3(r.q,sub3(mul3(b.v,2.f),a.v),delta),adv3(r.p,sub3(mul3(b.f,2.f),a.f),delta)};
   RHS c=rhs(C,trial);
   r.q=adv3(r.q,adv3(add3(a.v,c.v),b.v,4.f),delta/6.f);
   r.p=adv3(r.p,adv3(add3(a.f,c.f),b.f,4.f),delta/6.f);
 }
 V col={};
 Map3 m=forward3(r.q);
 if(!valid3(r.q)||!valid3(r.p)||!(m.rho>0.f)){
   states[id].status=3;
   write3(out,id,col,3);
   return;
 }
 float s;
 if(delta>0.f && (radial(m)>NEAR0||radial(forward3(r0.q))>NEAR0)
              && near3(r0.q,r.q,m,path,.5f/camera[17],col,&s)){
   Ray hit;
   float D=emit72(A,B,C,r0,r,a,delta,s,hit);
   if(!(D>0.f&&isfinite(D))){
     states[id].status=3;
     write3(out,id,{},3);
     return;
   }
   shift[id]=D;
   write3(out,id,v72paint::display(v72paint::radiance(col,D)),0);
   // The state marker prevents further propagation and a second shift
   // in trace(). The image status remains zero for a completed pixel.
   states[id]={hit,path+H0*delta*s,1};
   return;
 }
 if(final){
   // Past-directed covector, unit observer energy. E = p_t / sqrt(-g_tt)
   // for the coordinate-stationary source of incident light at t=0.
   float D=ratio72(energy72(C,r));
   if(!isfinite(D)||!(D>0.f)){
     states[id].status=3;
     write3(out,id,col,3);
     return;
   }
   shift[id]=D;
   // The incident radiation on tau=0 is the stationary scene rendered
   // through the initial spatial metric. Only the direction is needed.
   Frame bg={nullptr,nullptr,nullptr,0,0,0,0};
   RHS back=rhs(bg,r);
   r.p=mul3(r.p,rsqrtf(back.norm));
 }
 states[id]={r,path+H0*delta,0};
}
