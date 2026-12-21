#include "core.h"
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
API void edge_cpu(const double* a,const double* b,const double* g,double* out){D d=intrinsic_edge(read4(a),read4(b),Geo{g[0],g[1],g[2]});out[0]=d.v;for(int i=0;i<8;i++)out[i+1]=d.d[i];}
API void drift_cpu(double* q,double* v,const double* g,double dt,int count){V x=read4(q),u=read4(v);for(int i=0;i<count;i++)drift(x,u,dt,Geo{g[0],g[1],g[2]});write4(q,x);write4(v,u);}
API void project_cpu(double* q,const double* g){write4(q,project(read4(q),Geo{g[0],g[1],g[2]}));}
API void surface_cpu(const double* q,const double* v,const double* g,double* out){Surface s=surface(read4(q),read4(v),Geo{g[0],g[1],g[2]});write4(out,s.normal);out[4]=s.residual;out[5]=s.curvature;}
API void material_cpu(const double* c,double* s,const double* p,double ell,double dt,int update,double* out){
 Material m{p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7],p[8],int(p[9])};Response r=constitutive(read9(c),s,m,ell,dt,update!=0);
 write9(out,r.dWdC);out[9]=r.energy;out[10]=r.stretch;out[11]=r.vm;out[12]=r.pressure;out[13]=r.J;out[14]=r.valid;
}
