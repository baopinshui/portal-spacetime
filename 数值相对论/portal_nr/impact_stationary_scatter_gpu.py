"""Stable transpose of a stationary angular cloud.

Each output tensor component belongs to one thread. The CSR builder
preserves the order of the original receiver rows and stencil entries.
No atomics are used to sum signed sources. Frame changes alone use fma.
"""
import numpy as np

if __package__:
    from .solver import cp
else:
    from solver import cp


_CODE=r"""
extern "C" __global__ void own(const double *src,double *dst,const bool *active,
                               const bool *halo,const bool *deep,int *status,int n){
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=n)return;
    int p=id>>4;
    double x=src[id];
    if(active[p]) dst[id]=x;
    else{
        dst[id]=0.;
        if(x!=0.)atomicOr(status,halo[p]?1:(deep[p]?2:4));
    }
}
extern "C" __global__ void missing(const double *src,const bool *active,
                                   const bool *halo,const bool *deep,bool *mask,int n){
    int p=blockIdx.x*blockDim.x+threadIdx.x;
    if(p>=n)return;
    bool live=false;
    if(!(active[p]||halo[p]||deep[p])){
        #pragma unroll
        for(int j=0;j<16;j++)live|=src[16*p+j]!=0.;
    }
    mask[p]=live;
}
extern "C" __global__ void rotate(const double *src,const int *indices,
                                  const double *B,double *tmp,int n){
    int p=blockIdx.x*blockDim.x+threadIdx.x;
    if(p>=n)return;
    const double *x=src+16*indices[p];
    B+=16*p;
    double t[16];
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=0;j<4;j++){
        double s=0.;
        #pragma unroll
        for(int k=0;k<4;k++)s=fma(B[4*i+k],x[4*k+j],s);
        t[4*i+j]=s;
    }
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=0;j<4;j++){
        double s=0.;
        #pragma unroll
        for(int k=0;k<4;k++)s=fma(t[4*i+k],B[4*j+k],s);
        tmp[16*p+4*i+j]=s;
    }
}
extern "C" __global__ void reduce_csr(const double *tmp,double *dst,
    const int *target,const int *offset,const int *source,const double *w,
    double scale,int *rank,int channel,int order,int n){
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    const unsigned lanes=__ballot_sync(0xffffffffu,id<n);
    if(id>=n)return;
    int p=id>>4,c=id&15;
    double *a=dst+16*target[p]+c;
    double sum=*a;
    bool seen=false;
    for(int j=offset[p];j<offset[p+1];j++){
        double t=tmp[source[j]*16+c];
        if(w)t*=w[j];
        if(t!=0.)seen=true;
        sum+=scale*t;
    }
    if(channel && __any_sync(lanes,seen) && !(threadIdx.x%32))
        atomicMin(rank+channel,order);
    *a=sum;
}
"""
_mod=cp.RawModule(code=_CODE,options=('--fmad=false',))
def _call(k,n,*args):
    if n:_mod.get_function(k)(((n+127)//128,),(128,),(*args,np.int32(n)))


def _index(x):
    return cp.asarray(x,dtype=cp.int32,order='C')


class _Rows:
    def __init__(self,destination,w=None):
        ids=destination.ravel()
        if w is None:
            source=np.arange(len(ids),dtype=np.int32)
            weight=np.uint64(0)
        else:
            # Zero entries are padding and have no time derivative on this atlas.
            pos=np.flatnonzero(w.ravel())
            ids=ids[pos]
            source=pos//w.shape[1]
        order=np.argsort(ids,kind='stable')
        if w is not None:weight=cp.asarray(w.ravel()[pos[order]])
        dest,start=np.unique(ids[order],return_index=True)
        self.args=(_index(dest),_index(np.r_[start,len(order)]),_index(source[order]),weight)
        self.count=16*len(dest)

    def add(self,src,out,scale,rank,channel,order):
        _call('reduce_csr',self.count,src,out,*self.args,np.float64(scale),rank,np.int32(channel),np.int32(order))


def _rotate(src,idx,B):
    tmp=cp.empty((len(idx),4,4),dtype=cp.float64)
    _call('rotate',len(idx),src,idx,B,tmp)
    return tmp


class _Plan:
    def __init__(self,mask,ops):
        self.mask=mask
        self.ops=ops
        self.device=cp.asarray(mask,order='C')
        self.rows=[]
        flat=np.flatnonzero(mask)
        for op in ops:
            if not len(op.dst):continue
            idx=_index(flat[op.dst])
            J=cp.asarray(op.J,order='C')
            if hasattr(op,'src'):
                edge=(op.src,_Rows(op.idx,op.w))
                self.rows.append((idx,J,edge,None))
            else:
                readers=[(i,_index(j),cp.asarray(B,order='C'),_Rows(key))
                         for i,j,key,B in op.readers if len(j)]
                self.rows.append((idx,J,None,(op.size,_Rows(op.lookup,op.w),readers)))

    def apply(self,src,sites,out,rank,order):
        def send(i,rows,a):
            nonlocal order
            order+=1
            if i not in out:out[i]=cp.zeros(sites[i].state[0].shape,dtype=cp.float64)
            rows.add(a,out[i],(sites[0].dx/sites[i].dx)**3,rank,i,order)
        for idx,J,direct,corner in self.rows:
            value=_rotate(src,idx,J)
            if corner is None:send(*direct,value)
            else:
                size,rows,readers=corner
                raw=cp.zeros((size,4,4),dtype=cp.float64)
                rows.add(value,raw,1.,rank,0,order)
                for i,j,B,ch in readers:send(i,ch,_rotate(raw,j,B))
        return order


def distribute(cloud,stress,*,device=False):
    graph=cloud.graph
    sites=graph.sites
    window=getattr(cloud,'window',None)
    if window:
        if __package__:from .impact_stationary_resident import _occupied
        else:from impact_stationary_resident import _occupied
        expanded=cp.asarray(stress,dtype=cp.float64,order='C')
        if expanded.shape!=window.shape+(4,4):raise ValueError('wrong material workspace')
        window.complete(_occupied(expanded))
        stress=expanded[window.core]
        if not stress.flags.c_contiguous:
            if __package__:from .impact_stationary_window import copy_rows
            else:from impact_stationary_window import copy_rows
            stress=cp.empty(stress.shape,dtype=stress.dtype)
            copy_rows(stress,expanded[window.core],cp)
    if stress.shape!=sites[0].state[0].shape:raise ValueError('wrong receiver stress shape')
    fixed=getattr(cloud,'_fixed_rows',None)
    if fixed is None or fixed.mask is not graph.targets[0] or fixed.ops is not graph.edges[0]:
        cloud._fixed_rows=_Plan(graph.targets[0],graph.edges[0])
        cloud._owned=cp.asarray(graph.active[0],order='C')
    fixed=cloud._fixed_rows
    deep=getattr(cloud,'_deep_rows',None)
    if deep is None or deep.mask is not graph.deep or deep.ops is not graph.inset:
        cloud._deep_rows=deep=_Plan(graph.deep,graph.inset)
    x=cp.asarray(stress,dtype=cp.float64,order='C')
    y=cp.empty_like(x)
    status=cp.zeros(1,dtype=cp.int32)
    _call('own',x.size,x,y,cloud._owned,fixed.device,deep.device,status)
    mask=int(status.get()[0])
    if not mask and not window:return {0:x if device else (stress if isinstance(stress,np.ndarray) else x.get())}
    out={0:y}
    # An empty early edge must not change which nonzero edge first
    # inserts a chart into the ordered source dictionary.
    empty=np.iinfo(np.int32).max
    order=0
    rank=cp.asarray(np.array([0]+[empty]*(len(sites)-1),dtype=np.int32))
    if mask&1:order=fixed.apply(x,sites,out,rank,order)
    if mask&2:order=deep.apply(x,sites,out,rank,order)
    if mask&4:
        # A thermal bond can cross cells outside the particle stencil.
        # Do not add these cells to the checkpointed particle support.
        # Match Graph.distribute's final, separate extension in row order.
        missing=cp.empty_like(cloud._owned)
        _call('missing',missing.size,x,cloud._owned,fixed.device,deep.device,missing)
        extra=missing.get()
        plan=getattr(cloud,'_transient_rows',None)
        if plan is None or not np.array_equal(plan.mask,extra):
            cloud._transient_rows=plan=_Plan(extra,graph._extension(extra))
        order=plan.apply(x,sites,out,rank,order)
    if window:
        plan=getattr(cloud,'_window_plan',None)
        if plan is None or plan.ops is not window.rows:
            cloud._window_plan=plan=_Plan(window.mask,window.rows)
        plan.apply(expanded,sites,out,rank,order)
    ranks=rank.get()
    keys=[int(i) for i in np.argsort(ranks) if ranks[i]!=empty]
    return {i:(out[i] if device else out[i].get()) for i in keys}

