"""Manufactured isometries and a virtual-work check of the actual CUDA edge routine."""
import json
import sys
from pathlib import Path

import numpy as np
from run import HERE, RIM, cp, packed_geo


def check():
    cfg=json.loads((RIM/'config.json').read_text())
    g=cfg['geometry']; R,a,h=(g[k] for k in ('R','a','h')); L=np.pi*h/2
    source=('#define HD __device__ __forceinline__\n'+(RIM/'core.h').read_text()+
            (HERE/'slice.cu').read_text().split('extern "C"')[0]+'''
    extern "C" __global__ void probe(const V* p,const V* q,double* res,int n,Geo g){
        int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;
        Edge2 e=squared_arc(p[i],q[i],slice_shape(p[i],g),slice_shape(q[i],g),g);
        res[10*i]=e.square;write4(res+10*i+1,e.left);write4(res+10*i+5,e.right);
        double old=intrinsic_edge(p[i],q[i],g).v;res[10*i+9]=old*old;
    }''')
    kernel=cp.RawModule(code=source,options=('--std=c++17',)).get_function('probe')
    def measure(p,q):
        p,q=np.broadcast_arrays(p,q)
        p,q=(cp.asarray(np.ascontiguousarray(v.reshape(-1,4))) for v in (p,q))
        out=cp.empty((len(p),10))
        kernel(((len(p)+127)//128,),(128,),(p,q,out,np.int32(len(p)),packed_geo(g)))
        return out.get()
    def surface(s,x=None,angle=None):
        s=np.asarray(s)
        inner=abs(s)<L
        b=np.where(inner,a-h*np.cos(s/h),a+abs(s)-L)
        w=np.where(inner,h*np.sin(s/h),np.copysign(h,s))
        if angle is None:x,z=np.broadcast_arrays(x,b)
        else:x,z=R+b*np.cos(angle),b*np.sin(angle)
        return np.stack(np.broadcast_arrays(x,np.zeros_like(x),z,w),axis=-1)
    result={}
    for n in (64,128,192):
        dx=.88/n
        # The intrinsic face is exactly Euclidean in (x,s), including both seams.
        s,ang=np.meshgrid(np.linspace(-L-2*dx,L+2*dx,501),
                          np.linspace(0,np.pi,23))
        p=surface(s,R-.4);b=surface(s+dx*np.sin(ang),R-.4+dx*np.cos(ang))
        c=surface(s+dx*np.cos(ang),R-.4-dx*np.sin(ang))
        gel=cfg['materials']['gel']; mu=gel['mu']+gel['muv'];bulk=gel['bulk']
        young=9*mu*bulk/(3*bulk+mu)
        def strains(edges,col):
            aa,bb,cc=[e[:,col]/dx**2 for e in edges]
            G=np.zeros((len(aa),2,2))
            G[:,0,0]=aa;G[:,1,1]=bb;G[:,0,1]=G[:,1,0]=(aa+bb-cc)/2
            strain=.5*np.log(np.linalg.eigvalsh(G))
            tr=strain.sum(axis=1);dev2=(strain**2).sum(axis=1)-tr**2/3
            equiv=np.sqrt((2*mu*dev2+bulk*np.maximum(tr,0)**2)/young)
            return float(np.max(abs(strain))),float(equiv.max())
        face=[measure(u,v) for u,v in ((p,b),(p,c),(b,c))]
        strain,equiv=strains(face,0)
        # Flat Euclidean triangles wholly in the supporting half-plane of
        # the outer rim. The straight side along its tangent grazes the join.
        theta,slide=np.meshgrid(np.linspace(.01,np.pi/2-.01,121),np.linspace(-1,1,33))
        nx,nz=np.cos(theta),np.sin(theta)
        def outer(along,out):
            return np.stack([R+(a+out)*nx-along*nz,np.zeros_like(theta),
                             (a+out)*nz+along*nx,np.full_like(theta,h)],axis=-1)
        p=outer(slide*dx,1e-14);b=outer((slide+1)*dx,1e-14);c=outer(slide*dx,dx)
        outer_edges=[measure(u,v) for u,v in ((p,b),(p,c),(b,c))]
        length=np.array([dx,np.sqrt(2)*dx])
        p=surface(0,angle=np.zeros(2))
        q=surface(0,angle=length/(a-h))
        throat=np.max(abs(np.sqrt(measure(p,q)[:,0])/length-1))
        # Vary one endpoint of an oblique cap edge along the unit-speed s direction.
        s=np.linspace(-.8*L,.8*L,51);eps=1e-7
        p=surface(s,angle=.2);q=surface(s+.8*dx,angle=.2+.6*dx/(a-h))
        plus,minus=surface(s+eps,angle=.2),surface(s-eps,angle=.2)
        fd=(measure(plus,q)[:,0]-measure(minus,q)[:,0])/(2*eps)
        exact=np.sum(measure(p,q)[:,1:5]*(plus-minus)/(2*eps),axis=1)
        error=np.max(abs(fd-exact))/dx
        assert error<1e-6 and equiv<gel['onset'] and throat<.001
        result[n]=dict(flat_face_max_abs_principal_log_strain=strain,
                       flat_face_max_equivalent_strain=equiv,
                       old_edge_flat_face_max_equivalent_strain=strains(face,9)[1],
                       exterior_max_equivalent_strain=strains(outer_edges,0)[1],
                       old_edge_exterior_max_equivalent_strain=strains(outer_edges,9)[1],
                       throat_max_relative_length_error=float(throat),
                       energy_derivative_relative_error=float(error))
    return result


if __name__=='__main__':
    data=check()
    print(json.dumps(data,indent=2))
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(data,indent=2),encoding='utf8')
