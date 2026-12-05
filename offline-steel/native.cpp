// Independent reference backend. The running explicit solver is never modified.
#include "../offline-rim/core.h"
#include <vector>
#include <algorithm>
#define API extern "C" __declspec(dllexport)

#include "steel_law.h"
API int material_test(const double* c,const double* old,double* next,const double* pp,double ell,int damage,double* out){
 Material p{pp[0],pp[1],pp[2],pp[3],pp[4],pp[5],pp[6],pp[7],pp[8],int(pp[9])};
 SteelResponse r=steel_trial(read9(c),old,next,p,ell,damage!=0);
 write9(out,r.S);out[9]=r.stored;out[10]=r.potential;out[11]=r.vm;out[12]=r.J;out[13]=r.stretch;return r.valid;
}
API int geom(int nn,const double* input,const double* velocity,const double* gg,int retract,double* q,double* normal,double* accel,double* residual){
 Geo g{gg[0],gg[1],gg[2]};
 for(int i=0;i<nn;i++){
  V x=read4(input+4*i),v=read4(velocity+4*i);if(retract)x=project(x,g);
  Surface s=surface(x,v,g);if(!isfinite(dot(x,x))||!isfinite(s.residual)||!isfinite(dot(s.normal,s.normal))||!isfinite(s.curvature))return 0;
  write4(q+4*i,x);write4(normal+4*i,s.normal);write4(accel+4*i,s.normal*(-s.curvature));residual[i]=s.residual;
 }return 1;
}
#include "pullback.h"
API int evaluate_fem(int nn,int nt,const double* q,const int* tets,const double* inverse,const double* vol,const double* ell,
 const double* old,double* next,const double* gg,const double* pp,int damage,int initialize,const int* flat,const double* phase,double* reference,double* weights,double* force,double* diag,double* strain){
 Geo g{gg[0],gg[1],gg[2]};Material p{pp[0],pp[1],pp[2],pp[3],pp[4],pp[5],pp[6],pp[7],pp[8],int(pp[9])};
 std::fill(force,force+4*nn,0.);std::fill(diag,diag+32*nt,0.);std::fill(strain,strain+4*nt*6*16,0.);
 const double large=.5854101966249685,small=.1381966011250105;
 for(int t=0;t<nt;t++){
  M A=read9(inverse+9*t);double gradN[4][3]{};
  for(int i=0;i<3;i++)for(int j=0;j<3;j++){gradN[i+1][j]=A(i,j);gradN[0][j]-=A(i,j);}
  fem::J nodes[4][4],chi_nodes[4][3],gradient[3][3]{};
  for(int i=0;i<4;i++){
   for(int k=0;k<4;k++)nodes[i][k]=fem::var(q[4*tets[4*t+i]+k],4*i+k);
   if(!fem::coordinates(nodes[i],g,flat[t]!=0,phase[t],chi_nodes[i]))return 4;
  }
  if(flat[t]){for(int i=1;i<4;i++)if(nodes[i][2].v*nodes[0][2].v<=0)return 4;}
  else{double lo=chi_nodes[0][2].v,hi=lo;for(int i=1;i<4;i++){lo=fmin(lo,chi_nodes[i][2].v);hi=fmax(hi,chi_nodes[i][2].v);}if(hi-lo>=PI)return 4;}
  for(int k=0;k<3;k++)for(int j=0;j<3;j++)for(int i=0;i<4;i++)gradient[k][j]=gradient[k][j]+chi_nodes[i][k]*fem::J(gradN[i][j]);
  for(int gp=0;gp<4;gp++){
   int index=4*t+gp;const double* base=old+15*index;double* state=next+15*index;double weight=weights[index];
   if(base[10]>=1){for(int k=0;k<15;k++)state[k]=base[k];diag[8*index+1]=state[13]*weight;diag[8*index+2]=state[14]*weight;diag[8*index+7]=state[10];continue;}
   fem::J chi[3]{},F[3][3],C[3][3]{},elasticF[3][3]{};
   for(int k=0;k<3;k++)for(int i=0;i<4;i++)chi[k]=chi[k]+chi_nodes[i][k]*fem::J(i==gp?large:small);
   if(!fem::physical_gradient(chi,gradient,g,flat[t]!=0,F))return 4;
   M actual{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)actual(i,j)=F[i][j].v;
   if(initialize){
    double determinant=det3(actual);if(!(fabs(determinant)>0))return 16;
    M inverse{};
    for(int i=0;i<3;i++)for(int j=0;j<3;j++)inverse(i,j)=(actual((j+1)%3,(i+1)%3)*actual((j+2)%3,(i+2)%3)-actual((j+1)%3,(i+2)%3)*actual((j+2)%3,(i+1)%3))/determinant;
    write9(reference+9*index,inverse);weights[index]=weight=vol[t]*fabs(determinant)/4;
   }
   M ref=read9(reference+9*index);if(!(det3(mul(actual,ref))>0))return 16;
   for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)elasticF[i][j]=elasticF[i][j]+F[i][k]*fem::J(ref(k,j));
   M cv{};for(int i=0;i<3;i++)for(int j=0;j<3;j++){for(int k=0;k<3;k++)C[i][j]=C[i][j]+elasticF[k][i]*elasticF[k][j];cv(i,j)=C[i][j].v;}
   SteelResponse response=steel_trial(cv,base,state,p,ell[index],damage!=0);if(!response.valid)return 2;
   for(int k=0;k<16;k++){
    double df=0;for(int i=0;i<3;i++)for(int j=0;j<3;j++)df+=response.S(i,j)*C[i][j].d[k];
    force[4*tets[4*t+k/4]+k%4]-=weight*df;
    const int ii[6]={0,1,2,1,0,0},jj[6]={0,1,2,2,2,1};
    for(int j=0;j<6;j++)strain[(index*6+j)*16+k]=.5*(j<3?1:sqrt(2.))*C[ii[j]][jj[j]].d[k];
   }
   diag[8*index]=response.stored*weight;diag[8*index+1]=state[13]*weight;diag[8*index+2]=state[14]*weight;
   diag[8*index+3]=response.vm;diag[8*index+4]=response.J;diag[8*index+5]=response.stretch;diag[8*index+6]=response.potential*weight;diag[8*index+7]=state[10];
  }
 }
 return 0;
}
