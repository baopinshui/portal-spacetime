"""Geometric multigrid for the mass-shifted reference tetrahedral elasticity operator."""
import itertools
import numpy as np
from backend import cp

def tables(n,mu,bulk,rho,dx,kappa):
    # Uniform Freudenthal stencil has 27 boundary classes. Build each row once.
    coeff=np.zeros((27,27,3,3));mass=np.zeros(27)
    for cat in itertools.product(range(3),repeat=3):
        row=cat[0]*9+cat[1]*3+cat[2]
        for corner in itertools.product(range(2),repeat=3):
            if any((c==0 and k==1) or (c==2 and k==0) for c,k in zip(cat,corner)):continue
            for perm in itertools.permutations(range(3)):
                pts=np.vstack((np.zeros(3),np.cumsum(np.eye(3)[list(perm)],axis=0))).astype(int)
                matching=np.where((pts==corner).all(axis=1))[0]
                if not len(matching):continue
                inverse=np.linalg.inv((pts[1:]*dx).T)
                g=np.vstack((-inverse.sum(axis=0),inverse));u=g[matching[0]]
                mass[row]+=rho*dx**3/24
                for pt,v in zip(pts,g):
                    off=pt-np.asarray(corner)+1
                    coeff[row,off@[9,3,1]]+=kappa*dx**3/6*(mu*((u@v)*np.eye(3)+np.outer(v,u))+(bulk-2*mu/3)*np.outer(u,v))
        coeff[row,13]+=np.eye(3)*mass[row]
    return coeff,mass

SRC=r"""
__device__ int key(int i,int j,int k,int n){return (i*n+j)*n+k;}
__device__ int cat(int i,int n){return i==0?0:(i==n-1?2:1);}
extern "C" __global__ void complete_rows(int n,const float* K,const int* touched,float* rows,float* inv){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n*n*n||!touched[i])return;
 int bc=9*cat(i/(n*n),n)+3*cat(i/n%n,n)+cat(i%n,n);
 float* row=rows+i*243;for(int k=0;k<243;k++)row[k]+=K[bc*243+k];
 const float* a=row+13*9;float c[9];
 for(int j=0;j<3;j++)for(int k=0;k<3;k++)c[3*j+k]=a[3*((k+1)%3)+(j+1)%3]*a[3*((k+2)%3)+(j+2)%3]-a[3*((k+1)%3)+(j+2)%3]*a[3*((k+2)%3)+(j+1)%3];
 float det=a[0]*c[0]+a[1]*c[3]+a[2]*c[6];for(int k=0;k<9;k++)inv[9*i+k]=c[k]/det;
}
extern "C" __global__ void smooth(int n,const float* K,const float* D,const float* rhs,const float* u,float* out,int resid,
 const int* touched,const float* rows,const float* inv,int dynamic){
 int id=blockIdx.x*blockDim.x+threadIdx.x;if(id>=n*n*n)return;
 int i=id/(n*n),j=id/n%n,k=id%n,bc=9*cat(i,n)+3*cat(j,n)+cat(k,n);
 bool varying=dynamic&&touched[id];
 const float* row=varying?rows+id*27*9:K+bc*27*9;const float* inverse=varying?inv+id*9:D+bc*9;
 float r[3]={rhs[3*id],rhs[3*id+1],rhs[3*id+2]};
 for(int o=0;o<27;o++){int di=o/9-1,dj=o/3%3-1,dk=o%3-1;
  if((di<0||dj<0||dk<0)&&(di>0||dj>0||dk>0))continue;
  if(i+di<0||i+di>=n||j+dj<0||j+dj>=n||k+dk<0||k+dk>=n)continue;
  int at=3*key(i+di,j+dj,k+dk,n);
  for(int a=0;a<3;a++)for(int b=0;b<3;b++)r[a]-=row[9*o+3*a+b]*u[at+b];
 }
 for(int a=0;a<3;a++){float d=0;for(int b=0;b<3;b++)d+=inverse[3*a+b]*r[b];
  out[3*id+a]=resid?r[a]:u[3*id+a]+.55f*d;}
}
extern "C" __global__ void restrict_grid(int nc,const float* fine,float* coarse){
 int id=blockIdx.x*blockDim.x+threadIdx.x;if(id>=nc*nc*nc)return;int nf=2*nc-1;
 int i=2*(id/(nc*nc)),j=2*(id/nc%nc),k=2*(id%nc);float s[3]={};
 for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){
  if(i+a<0||i+a>=nf||j+b<0||j+b>=nf||k+c<0||k+c>=nf)continue;
  float w=(a?.5f:1)*(b?.5f:1)*(c?.5f:1);int pos=3*key(i+a,j+b,k+c,nf);
  for(int m=0;m<3;m++)s[m]+=w*fine[pos+m];
 }
 for(int m=0;m<3;m++)coarse[3*id+m]=s[m];
}
extern "C" __global__ void prolong_grid(int nf,const float* coarse,float* fine){
 int id=blockIdx.x*blockDim.x+threadIdx.x;if(id>=nf*nf*nf)return;int nc=(nf+1)/2;
 int i=id/(nf*nf),j=id/nf%nf,k=id%nf;float s[3]={};
 for(int a=0;a<=(i&1);a++)for(int b=0;b<=(j&1);b++)for(int c=0;c<=(k&1);c++){
  int pos=3*key(i/2+a,j/2+b,k/2+c,nc);for(int m=0;m<3;m++)s[m]+=coarse[pos+m];}
 float w=1.f/((1+(i&1))*(1+(j&1))*(1+(k&1)));
 for(int m=0;m<3;m++)fine[3*id+m]+=w*s[m];
}
extern "C" __global__ void dense(int N,const float* matrix,const float* rhs,float* out){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=N)return;float sum=0;
 for(int j=0;j<N;j++)sum+=matrix[i*N+j]*rhs[j];out[i]=sum;
}
"""
class Hierarchy:
    def __init__(self,n,dx,material,kappa):
        self.module=cp.RawModule(code=SRC)
        self.k={name:self.module.get_function(name) for name in ('smooth','restrict_grid','prolong_grid','dense','complete_rows')}
        self.kappa=kappa;self.dynamic=[];self.varying=False
        self.levels=[]
        while True:
            K,_=tables(n,material['mu'],material['bulk'],material['rho'],dx,kappa)
            self.levels.append((n,cp.asarray(K,dtype='f'),cp.asarray(np.linalg.inv(K[:,13]),dtype='f')))
            if n<=5 or n%2==0:break
            n=(n+1)//2;dx*=2
        self.inverse=None
        if n<=5:
            A=np.zeros((3*n**3,3*n**3));ids=np.arange(n**3).reshape(n,n,n)
            for idx in np.ndindex(ids.shape):
                bc=sum(w*(0 if i==0 else 2 if i==n-1 else 1) for i,w in zip(idx,(9,3,1)));r=3*ids[idx]
                for off in np.ndindex(3,3,3):
                    loc=tuple(i+d-1 for i,d in zip(idx,off))
                    if min(loc)<0 or max(loc)>=n:continue
                    j=3*ids[loc];A[r:r+3,j:j+3]=K[bc,off[0]*9+off[1]*3+off[2]]
            self.inverse=cp.asarray(np.linalg.inv(A),dtype='f')

    def call(self,key,count,*args):
        self.k[key](((count+127)//128,),(128,),args)

    def update_material(self,solver):
        active=cp.flatnonzero((solver.trial_diag[:,3]>solver.diag[:,3]+1e-12)|(solver.trial_diag[:,7]>0))
        self.varying=bool(active.size)
        if not self.varying:return
        if not self.dynamic:
            for n,_,_ in self.levels:
                self.dynamic.append((cp.empty(n**3,cp.int32),cp.empty((n**3,243),'f'),cp.empty((n**3,9),'f')))
        for level,(n,K,_) in enumerate(self.levels):
            touched,rows,inv=self.dynamic[level];touched.fill(0);rows.fill(0)
            solver.launch('steel_soft_rows',active.size,np.int32(active.size),active,solver.arr['tets'],solver.arr['inv'],
                solver.gp,solver.next_gp,np.int32(self.levels[0][0]),np.int32(n),np.int32(2**level),
                np.float64(solver.dx),np.float64(self.kappa),solver.mat,rows,touched)
            self.call('complete_rows',n**3,np.int32(n),K,touched,rows,inv)

    def cycle(self,rhs,l=0):
        n,K,D=self.levels[l];N=n**3;out=cp.zeros_like(rhs)
        extra=(*self.dynamic[l],np.int32(1)) if self.varying else (np.uint64(0),)*3+(np.int32(0),)
        if l==len(self.levels)-1 and self.inverse is not None:
            self.call('dense',3*N,np.int32(3*N),self.inverse,rhs,out)
            if self.varying:
                tmp=cp.empty_like(rhs);correction=cp.empty_like(rhs)
                for _ in range(2):
                    self.call('smooth',N,np.int32(n),K,D,rhs,out,tmp,np.int32(1),*extra)
                    self.call('dense',3*N,np.int32(3*N),self.inverse,tmp,correction);out+=correction
            return out
        tmp=cp.empty_like(rhs)
        def relax(count):
            nonlocal out,tmp
            for _ in range(count):
                self.call('smooth',N,np.int32(n),K,D,rhs,out,tmp,np.int32(0),*extra);tmp,out=out,tmp
        relax(3)
        if l+1<len(self.levels):
            self.call('smooth',N,np.int32(n),K,D,rhs,out,tmp,np.int32(1),*extra)
            nc=self.levels[l+1][0];cr=cp.empty((nc**3,3),dtype='f')
            self.call('restrict_grid',nc**3,np.int32(nc),tmp,cr)
            corr=self.cycle(cr,l+1)
            self.call('prolong_grid',N,np.int32(n),corr,out)
        relax(3)
        return out
