"""GPU broad and narrow phase with stable CPU contact ordering."""
import numpy as np
from numba import njit
if __package__:
    from .solver import cp
    from . import impact_contact as ct
else:
    from solver import cp
    import impact_contact as ct


@njit(cache=not __package__,nogil=True)
def _build(x,items,pad):
    return ct._index(x,items,0,pad)


_CODE=r"""
using I=long long;
struct V {double x,y,z;};
__device__ V sub(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
__device__ V mul(V a,double s){return {a.x*s,a.y*s,a.z*s};}
__device__ V divv(V a,double s){return {a.x/s,a.y/s,a.z/s};}
__device__ V cross(V a,V b){
    return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
__device__ double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
__device__ int bin(double x,double origin,double scale,int size){
    if(x<=origin)return 0;
    double t=(x-origin)*scale;
    return t>=size?size-1:(int)t;
}
__device__ bool adjacent(const I *links,int a,int b,int c,int d,int e){
    if(!links||(links[3*a+2]|links[3*b+2]|links[3*c+2]|links[3*d+2]|links[3*e+2])!=3)return false;
    #pragma unroll
    for(int l=0;l<2;l++){
        I k=links[3*a+l];
        if(k&&(k==links[3*b]||k==links[3*b+1])&&(k==links[3*c]||k==links[3*c+1])
           &&(k==links[3*d]||k==links[3*d+1])&&(k==links[3*e]||k==links[3*e+1]))return true;
    }
    return false;
}
__device__ bool outside(V axis,V u,V v,V w,double margin,bool edge){
    double bound=(fabs(axis.x)+fabs(axis.y)+fabs(axis.z))*margin;
    double a=dot(u,axis),b=dot(v,axis),c=dot(w,axis);
    if(edge)return fmin(c,c+b)>fmax(0.,a)+bound||fmax(c,c+b)<fmin(0.,a)-bound;
    return c>fmax(fmax(0.,a),b)+bound||c<fmin(fmin(0.,a),b)-bound;
}
__device__ bool nearPair(const V *x,int a,int b,int c,int d,double margin,bool edge){
    V u=sub(x[b],x[a]),v=edge?sub(x[d],x[c]):sub(x[c],x[a]),w=sub(x[edge?c:d],x[a]);
    V n=cross(u,v);
    if(outside(n,u,v,w,margin,edge)||outside(cross(n,u),u,v,w,margin,edge)
      ||outside(cross(n,v),u,v,w,margin,edge))return false;
    V axis=edge?sub(mul(w,dot(u,u)),mul(u,dot(u,w))):cross(n,sub(u,v));
    return !outside(axis,u,v,w,margin,edge);
}
__device__ double depth(const V *x,int a,int b,int p,int q,int r){
    V u=sub(x[q],x[p]),v=sub(x[r],x[p]);
    V n=cross(u,v);
    double h=sqrt(dot(n,n));
    if(!(h>0.))return __longlong_as_double(0x7ff0000000000000ll);
    n=divv(n,h);
    V A=sub(x[a],x[p]),B=sub(x[b],x[p]);
    double L=dot(A,n),R=dot(B,n);
    if(L*R>=0.)return 0.;
    V w=divv(sub(mul(A,R),mul(B,L)),R-L);
    double e1=dot(cross(w,v),n),e2=dot(cross(u,w),n),e3=h-e1-e2;
    if(fmin(fmin(e1,e2),e3)<=0.)return 0.;
    double d=fmin(fabs(L),fabs(R));
    V edge=sub(x[b],x[a]);
    #pragma unroll
    for(int k=0;k<3;k++){
        V other=k==0?u:(k==1?v:sub(v,u));
        V direction=cross(edge,other);
        double size=sqrt(dot(direction,direction));
        if(size>0.){
           V rel=k<2?A:sub(x[a],x[q]);
           d=fmin(d,fabs(dot(direction,rel))/size);
        }
    }
    return d;
}
__device__ bool apart(double lo,double hi,double a,double b,double c,double margin){
    return hi+margin<fmin(fmin(a,b),c)||lo-margin>fmax(fmax(a,b),c);
}
extern "C" __global__ void query(const V *x,const I *objects,const I *edges,
        const I *ptr,const I *ids,const I *links,const char *use,const double *side,
        double x0,double y0,double sx,double sy,int nx,int ny,int count,int kind,
        int crossOnly,double margin,int *output,int capacity,int *size,unsigned long long *worst){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    bool edge=kind==2,audit=kind==1;
    int l=kind?edges[2*i]:i,r=kind?edges[2*i+1]:i;
    if(!audit&&!use[l])return;
    V u=x[l],v=x[r];
    double lx=fmin(u.x,v.x),hx=fmax(u.x,v.x),ly=fmin(u.y,v.y),hy=fmax(u.y,v.y);
    double lz=fmin(u.z,v.z),hz=fmax(u.z,v.z);
    int left=bin(lx,x0,sx,nx),right=bin(hx,x0,sx,nx);
    int bottom=bin(ly,y0,sy,ny),top=bin(hy,y0,sy,ny);
    int ordinal=0;
    double peak=0.;
    for(int iy=bottom;iy<=top;iy++)for(int ix=left;ix<=right;ix++){
        int cell=ix+iy*nx,end=ptr[cell+1];
        for(int z=ptr[cell];z<end;z++){
            int j=ids[z];
            if(edge&&j<=i)continue;
            const I *item=objects+(edge?2:3)*j;
            int a=item[0],b=item[1],c=edge?a:item[2];
            if(crossOnly&&side[l]==side[a])continue;
            if(l==a||l==b||l==c||r==a||r==b||r==c)continue;
            V P=x[a],Q=x[b],R=x[c];
            if(apart(lz,hz,P.z,Q.z,R.z,margin)||apart(lx,hx,P.x,Q.x,R.x,margin)
                ||apart(ly,hy,P.y,Q.y,R.y,margin)||adjacent(links,l,r,a,b,c))continue;
            if(audit){
                peak=fmax(peak,depth(x,l,r,a,b,c));
                continue;
            }
            // Each object is a rectangle of bins. Only its first shared
            // bin in row-major order can emit a pair, just as CPU seen[].
            if(ix>left&&bin(fmin(fmin(P.x,Q.x),R.x)-margin,x0,sx,nx)<ix)continue;
            if(iy>bottom&&bin(fmin(fmin(P.y,Q.y),R.y)-margin,y0,sy,ny)<iy)continue;
            if(edge?!nearPair(x,l,r,a,b,margin,true):!nearPair(x,a,b,c,l,margin,false))continue;
            int id=atomicAdd(size,1);
            if(id>=capacity)continue;
            int *q=output+7*id;
            q[0]=i;q[1]=ordinal++;
            bool less=side[l]<=side[a];
            if(edge){
                q[2]=less?l:a;q[3]=less?r:b;q[4]=less?a:l;q[5]=less?b:r;q[6]=2;
            }else{
                q[2]=a;q[3]=b;q[4]=c;q[5]=l;q[6]=less?0:1;
            }
        }
    }
    if(peak>0.)atomicMax(worst,(unsigned long long)__double_as_longlong(peak));
}
"""
_kernel=cp.RawKernel(_CODE,'query',options=('--fmad=false',))
_null=np.uint64(0)


def _call(x,objects,edges,ptr,ids,links,use,side,grid,count,kind,cross,margin,out,capacity,size,worst):
    args=(x,objects,edges,ptr,ids,links,use,side,*map(np.float64,grid[:4]),*map(np.int32,grid[4:]),
          np.int32(count),np.int32(kind),np.int32(cross),np.float64(margin),out,np.int32(capacity),size,worst)
    _kernel(((count+127)//128,),(128,),args)


def _idx(v):
    return cp.asarray(v,dtype=cp.int64,order='C') if v is not None else _null


def items(x,tri,edges,use,side,margin,links=None,cross_only=False):
    # The live charts are sparse. Dense pathological overlaps return to
    # the growing host list rather than committing a truncated prefix.
    limit=max(1024,len(x)*4)
    result=cp.empty((limit,7),cp.int32)
    n=cp.zeros(1,cp.int32)
    nodes=cp.asarray(x,dtype=cp.float64,order='C')
    edge=_idx(edges)
    lk=_idx(links)
    mask=cp.asarray(use,dtype=cp.bool_,order='C')
    signs=cp.asarray(side,dtype=cp.float64,order='C')
    for kind,objects in ((0,tri),(2,edges)):
        if not len(objects):continue
        grid,ptr,js=_build(x,objects,margin)
        _call(nodes,edge if kind else _idx(objects),edge,_idx(ptr),_idx(js),lk,mask,signs,
              grid,len(edges) if kind else len(x),kind,cross_only,margin,result,limit,n,_null)
    count=int(n.get()[0])
    if count>limit:return None
    if not count:return np.empty((0,5),np.int64)
    values=result[:count].get()
    order=np.lexsort((values[:,1],values[:,0],values[:,6]==2))
    return np.ascontiguousarray(values[order,2:],np.int64)


def crossing(x,tri,edges,links=None):
    grid,ptr,js=_build(x,tri,1.e-14)
    worst=cp.zeros(1,cp.float64)
    _call(cp.asarray(x,dtype=cp.float64,order='C'),_idx(tri),_idx(edges),_idx(ptr),_idx(js),_idx(links),
          _null,_null,grid,len(edges),1,False,0.,_null,0,_null,worst)
    value=float(worst.get()[0])
    if not np.isfinite(value):raise ArithmeticError('collapsed material triangle')
    return value

