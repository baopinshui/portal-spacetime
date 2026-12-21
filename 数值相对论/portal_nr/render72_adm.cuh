// Insert after sample3 and before metric. Each float4 packet contains
// [X,B,C,Y], [E,Z,log(alpha),beta_x], [beta_y,beta_z,0,0] for null
// propagation. A spatial slice uses two packets, with unused lanes zero.
// This is adm.encode order permuted by the same packing as sample3.
#ifdef V72_ADM
#define V72_FACTOR_DIFF 1

// Sym stores the lower triangular entries (11,21,31,22,32,33) of L here.
// No cofactor inverse of a rounded, possibly ill-conditioned L L^T.
DEV V adm72solve(const G &g,V p){
 const Sym &l=g.L;
 float a=p.x/l.xx;
 float b=fmaf(-l.xy,a,p.y)/l.yy;
 float c=fmaf(-l.yz,b,fmaf(-l.xz,a,p.z))/l.zz;
 return vec(a,b,c);
}
DEV V adm72solveT(const G &g,V p){
 const Sym &l=g.L;
 float c=p.z/l.zz;
 float b=fmaf(-l.yz,c,p.y)/l.yy;
 float a=fmaf(-l.xy,b,fmaf(-l.xz,c,p.x))/l.xx;
 return vec(a,b,c);
}

// Packed lower triangle of A B^T. The scalar metric outputs are also
// useful for auditing. A Hamiltonian using only L and dL eliminates them.
DEV Sym adm72product(Sym a,Sym b){
 return {a.xx*b.xx,a.xy*b.xx,a.xz*b.xx,
         a.xy*b.xy+a.yy*b.yy,a.xz*b.xy+a.yz*b.yy,
         a.xz*b.xz+a.yz*b.yz+a.zz*b.zz};
}
DEV Sym adm72plus(Sym a,Sym b){
 return {a.xx+b.xx,a.xy+b.xy,a.xz+b.xz,a.yy+b.yy,a.yz+b.yz,a.zz+b.zz};
}
DEV float adm72restore(float base,float change,float full){
 // Use the increment near equilibrium and the factored expression when
 // subtracting a large background would lose a small final component.
 return fabsf(change)<=.5f*fabsf(base)?base+change:full;
}
DEV Sym adm72restore(Sym a,Sym b,Sym c){
 return {adm72restore(a.xx,b.xx,c.xx),adm72restore(a.xy,b.xy,c.xy),
         adm72restore(a.xz,b.xz,c.xz),adm72restore(a.yy,b.yy,c.yy),
         adm72restore(a.yz,b.yz,c.yz),adm72restore(a.zz,b.zz,c.zz)};
}

// Differentiate once, including the reference coframe at the ray position.
// dg enters as the analytic reference derivative and leaves as the full jet.
// Its lapse slot carries d log(alpha), as required by the null Hamiltonian.
DEV void adm72jet(const Sym &o,const Sym &inc,const Sym &e,const G &g,
                  const G &du,G &dg){
 const Sym b=dg.s;
 const float a=.5f*b.xx/o.xx;
 const float c=fmaf(-a,o.xy,b.xy)/o.xx;
 const float h=fmaf(-a,o.xz,b.xz)/o.xx;
 const float d=(.5f*b.yy-o.xy*c)/o.yy;
 const float j=(b.yz-o.xy*h-o.xz*c-o.yz*d)/o.yy;
 const float f=(.5f*b.zz-o.xz*h-o.yz*j)/o.zz;
 const Sym ref={a,c,h,d,j,f},v=du.s,l=g.L;
 const Sym dl={l.xx*(v.xx+a/o.xx),c+v.xy,h+v.xz,
               l.yy*(v.yy+d/o.yy),j+v.yz,l.zz*(v.zz+f/o.zz)};
 dg.L=dl;
 // d[(L-L0)L^T+L0(L-L0)^T], with an accurate d(L-L0).
 const Sym di={a*e.xx+l.xx*v.xx,v.xy,v.xz,d*e.yy+l.yy*v.yy,v.yz,f*e.zz+l.zz*v.zz};
 const Sym delta=adm72plus(adm72plus(adm72product(di,l),adm72product(inc,dl)),
                           adm72plus(adm72product(ref,inc),adm72product(o,di)));
 dg.s=adm72restore(b,delta,adm72plus(adm72product(dl,l),adm72product(l,dl)));
#if LIGHT
 dg.shift=du.shift;
 dg.lapse=du.tt;
 const V u=adm72solve(g,g.shift);
 const V db=vec(dl.xx*u.x,dl.xy*u.x+dl.yy*u.y,
                dl.xz*u.x+dl.yz*u.y+dl.zz*u.z);
 const V dv=adm72solve(g,sub3(du.shift,db));
 dg.tt=2.f*(dot3(u,dv)-g.lapse*g.lapse*du.tt);
#endif
}

DEV void sample72(const Frame &fr,V q,G &g,G &gx,G &gy,G &gz){
 // Interpolate the increments before any nonlinear transform. sample3
 // owns the complete cubic stencil, periodic crop and invalid-crop mark.
 G u={},ux={},uy={},uz={};
 sample3(fr,q,u,ux,uy,uz);
 const Sym b=g.s,v=u.s;
 const float a=sqrtf(b.xx),c=b.xy/a,h=b.xz/a;
 const float d=sqrtf(fmaf(-c,c,b.yy)),j=fmaf(-c,h,b.yz)/d;
 const float f=sqrtf(fmaf(-j,j,fmaf(-h,h,b.zz)));
 const Sym o={a,c,h,d,j,f};
 // exp retains a tiny positive diagonal even if 1 + expm1 rounds to zero.
 g.L={a*expf(v.xx),c+v.xy,h+v.xz,d*expf(v.yy),j+v.yz,f*expf(v.zz)};
 const Sym e={expm1f(v.xx),0.f,0.f,expm1f(v.yy),0.f,expm1f(v.zz)};
 const Sym inc={a*e.xx,v.xy,v.xz,d*e.yy,v.yz,f*e.zz};
 const Sym delta=adm72plus(adm72product(inc,g.L),adm72product(o,inc));
 g.s=adm72restore(b,delta,adm72product(g.L,g.L));
#if LIGHT
 g.shift=u.shift;
 g.lapse=expf(u.tt);
 const V shift=adm72solve(g,g.shift);
 const float norm=dot3(shift,shift);
 g.tt=adm72restore(g.tt,norm-expm1f(2.f*u.tt),fmaf(-g.lapse,g.lapse,norm));
#endif
 adm72jet(o,inc,e,g,ux,gx);
 adm72jet(o,inc,e,g,uy,gy);
 adm72jet(o,inc,e,g,uz,gz);
}
#endif
