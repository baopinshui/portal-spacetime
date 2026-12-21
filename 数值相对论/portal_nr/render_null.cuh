// Past null Hamiltonian. State carries the three spatial covectors, and
// k^0=-sqrt(gamma^{ij} p_i p_j)/alpha follows from the mass shell. This
// keeps time as independent variable and retains arbitrary shift and lapse.
extern "C" __global__ void stepnull(const float4*start,const float4*mid,const float4*finish,
 const float *x,const float *y,int nx,int ny,int nz,int zbase,float delta,
 State3*states,uchar4 *out,float *shift,const float *camera,int w,int h,int initial,int final){
 int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y*blockDim.y+threadIdx.y;
 if(i>=w||j>=h)return;
 int id=(blockIdx.z*h+j)*w+i;
 if(!initial&&states[id].status)return;
 Ray r=initial?camera3(camera,i,j):states[id].r;
 float path=initial?0.f:states[id].path;
 Frame A={start,x,y,nx,ny,nz,zbase};
 Frame B={mid,x,y,nx,ny,nz,zbase};
 Frame C={finish,x,y,nx,ny,nz,zbase};
 V oldq=r.q;
 if(delta>0.f){
   RHS a=rhs(A,r);
   RHS b=rhs(B,advance3(r,a,.5f*delta));
   Ray trial={adv3(r.q,sub3(mul3(b.v,2.f),a.v),delta),adv3(r.p,sub3(mul3(b.f,2.f),a.f),delta)};
   RHS c=rhs(C,trial);
   r.q=adv3(r.q,adv3(add3(a.v,c.v),b.v,4.f),delta/6.f);
   r.p=adv3(r.p,adv3(add3(a.f,c.f),b.f,4.f),delta/6.f);
 }
 V col={};
 if(!valid3(r.q)||!valid3(r.p)){
   states[id].status=3;
   write3(out,id,col,3);
   return;
 }
 Map3 m=forward3(r.q);
 if(radial(m)>4.75f && near3(oldq,r.q,m,path,.5f/camera[17],col)){
   // The short backward cone of this camera must be free of emitters.
   // Reject a foreground hit rather than using an incorrect emission time.
   write3(out,id,col,2);
   states[id].status=1;
   return;
 }
 if(final){
   // Past-directed covector, unit observer energy. E = p_t / sqrt(-g_tt)
   // for the coordinate-stationary source of incident light at t=0.
   G g={},gx={},gy={},gz={};
   metric(C,r.q,g,gx,gy,gz);
   Sym inv=g.s.inverse();
   float alpha2=inv.form(g.shift)-g.tt;
   float pt=sqrtf(alpha2*inv.form(r.p))+dot3(g.shift,inv.apply(r.p));
   float D=sqrtf(-g.tt)/pt;
   if(!isfinite(D)||!(D>0.f)){
     states[id].status=3;
     write3(out,id,col,3);
     return;
   }
   shift[id]=D;
   // The incident radiation on tau=0 is the stationary scene rendered
   // through the initial spatial metric. Only the direction is needed.
   Frame bg={nullptr,nullptr,nullptr,0,0,0,0};
   RHS a=rhs(bg,r);
   r.p=mul3(r.p,rsqrtf(a.norm));
 }
 states[id]={r,path+H0*delta,0};
}
