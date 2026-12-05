// Meridional restriction y=0 of core.h. Coordinates are ordered (x,0,z,w).
struct Shape { V normal, meridian, azimuth; double k; };
HD Shape slice_shape(V q, Geo g){
 Shape h{};
 double u=q[0]-fmin(g.R,fmax(-g.R,q[0])), d=hypot(u,q[2]);
 if(d>=g.a){h.normal[3]=copysign(1.,q[3]);return h;}
 double c=hypot(d-g.a,q[3]), A=(d-g.a)/c, B=q[3]/c, x=u/d,z=q[2]/d;
 h.normal=V{{A*x,0,A*z,B}};
 h.meridian=V{{-B*x,0,-B*z,A}};
 if(u!=0){h.azimuth=V{{-z,0,x,0}};h.k=A/d;}
 return h;
}
HD V shape_derivative(Shape s,V d,Geo g){
 return s.meridian*(dot(d,s.meridian)/g.h)+s.azimuth*(s.k*dot(d,s.azimuth));
}
struct Edge2 {double square;V left,right;};
HD Edge2 squared_arc(V a,V b,Shape A,Shape B,Geo g){
 // For a short intrinsic geodesic the chord-squared deficit is
 // (k_normal * length^2)^2 / 12. Differentiate the same scalar used for energy.
 V d=b-a, dn=B.normal-A.normal;
 double bend=dot(dn,d);
 V common=d*2+dn*(bend/6);
 return {dot(d,d)+bend*bend/12,common*(-1)-shape_derivative(A,d,g)*(bend/6),
         common+shape_derivative(B,d,g)*(bend/6)};
}
extern "C" {
__global__ void advance_slice(const V* q,const V* v,const V* f,const double* mass,
 V* next,V* half,Shape* shapes,int n,double dt,Geo g,int* bad){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=n||*bad)return;
 V p=q[i],vel=v[i]+tangent(p,f[i],g)*(.5*dt/mass[i]),end=p+vel*dt;
 bool flat=p[3]==copysign(g.h,p[3]) && (p[2]*end[2]>0&&fmin(fabs(p[2]),fabs(end[2]))>=g.a
              || p[0]*end[0]>0&&fmin(fabs(p[0]),fabs(end[0]))>=g.R+g.a);
 if(flat)p=end;else drift(p,vel,dt,g);
 if(!(fabs(surface(p,vel,g).residual)<1e-9&&isfinite(dot(vel,vel)))){atomicOr(bad,4);return;}
 next[i]=p;half[i]=vel;shapes[i]=slice_shape(p,g);
}
__global__ void triangle_force(const V* q,const Shape* shapes,const int4* triangles,
 const double* state,double* dest,V* forces,double* diagnostic,int nt,Geo g,Material mat,
 double dx,double dt,const int* steps,int* bad){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=nt||*bad)return;
 const double* old=state+NS*i;double* st=dest+NS*i;
 for(int j=0;j<NS;j++)st[j]=old[j];
 double* diag=diagnostic+2*i;
 if(old[10]>=1){forces[3*i]=forces[3*i+1]=forces[3*i+2]=V{};diag[0]=diag[1]=0;return;}
 int4 t=triangles[i];V a=q[t.x],b=q[t.y],c=q[t.z],u=b-a,v=c-a;
 Shape A=shapes[t.x],B=shapes[t.y],C=shapes[t.z];
 V cross={{u[2]*v[3]-u[3]*v[2],0,u[3]*v[0]-u[0]*v[3],u[0]*v[2]-u[2]*v[0]}};
 if(!(t.w*dot(cross,(A.normal+B.normal+C.normal))>0)){atomicOr(bad,16);return;}
 Edge2 ab=squared_arc(a,b,A,B,g),ac=squared_arc(a,c,A,C,g),bc=squared_arc(b,c,B,C,g);
 M gram=eye();double scale=1/(dx*dx);
 gram(0,0)=ab.square*scale;gram(1,1)=ac.square*scale;
 gram(0,1)=gram(1,0)=.5*(ab.square+ac.square-bc.square)*scale;
 Response res=constitutive(gram,st,mat,dx/sqrt(2.),dt,true);
 if(!res.valid){atomicOr(bad,2);return;}
 // Unused by the gel law. Store the first accepted step for each transition.
 if(old[10]==0&&st[10]>0)st[11]=*steps+1;
 if(old[10]<1&&st[10]==1)st[9]=*steps+1;
 M S=res.dWdC;double p=-.5*(S(0,0)+S(0,1)),r=-.5*(S(1,1)+S(0,1)),s=.5*S(0,1);
 forces[3*i]=ab.left*p+ac.left*r;forces[3*i+1]=ab.right*p+bc.left*s;
 forces[3*i+2]=ac.right*r+bc.right*s;
 diag[0]=res.energy;diag[1]=res.stretch;
}
__global__ void finish_slice(const V* q,V* vel,V* force,const Shape* shapes,const double* mass,
 const V* corner,const int* offsets,const int* incidence,const int* head,const int* next,
 const int* cells,double* energy,int n,double dt,double diam,double stiff,unsigned mask,int* bad){
 int i=blockDim.x*blockIdx.x+threadIdx.x;if(i>=n||*bad)return;
 V f{};for(int j=offsets[i];j<offsets[i+1];j++)f=f+corner[incidence[j]];
 const int* cc=cells+4*i;V pos=q[i];double E=0;
 // The y=0 slice needs only the 27 occupied-neighbour directions.
 for(int x=cc[0]-1;x<=cc[0]+1;x++)for(int z=cc[2]-1;z<=cc[2]+1;z++)
 for(int w=cc[3]-1;w<=cc[3]+1;w++){
  for(int j=head[hash4(x,0,z,w,mask)];j>=0;j=next[j]){
   if(j==i||cells[4*j]!=x||cells[4*j+2]!=z||cells[4*j+3]!=w)continue;
   V d=pos-q[j];double l2=dot(d,d);if(l2>=diam*diam)continue;
   if(!(l2>0)){atomicOr(bad,8);return;}
   double l=sqrt(l2),gap=diam-l;f=f+d*(stiff*gap/l);E+=.25*stiff*gap*gap;
  }
 }
 V normal=shapes[i].normal;force[i]=f;vel[i]=vel[i]+(f-normal*dot(normal,f))*(.5*dt/mass[i]);
 energy[i]=E;if(!isfinite(dot(vel[i],vel[i])))atomicOr(bad,4);
}
__global__ void accept_slice(int* steps,const int* bad){if(!*bad)++*steps;}
}
