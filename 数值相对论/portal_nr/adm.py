"""Signature-preserving metric coordinates and analytic jets for mesh transfer.

The ten upper-triangle slots become log alpha, beta_x, beta_y, beta_z,
log L11, L21, L31, log L22, L32, log L33, with gamma=L L.T. Beta is
covariant. Both representations are *increments* from the same ultrastatic
background. Subtract products algebraically to preserve weak perturbations.
"""
import numpy as np


class _Dual:
    """First differential, nested once for exact mixed partials."""
    __slots__=('v','d')
    __array_priority__=1000

    def __init__(self,value,derivative):
        self.v,self.d=value,derivative

    def __add__(self,b):
        if isinstance(b,_Dual):return _Dual(self.v+b.v,self.d+b.d)
        return _Dual(self.v+b,self.d)
    __radd__=__add__

    def __sub__(self,b):
        if isinstance(b,_Dual):return _Dual(self.v-b.v,self.d-b.d)
        return _Dual(self.v-b,self.d)

    def __rsub__(self,b):
        return _Dual(b-self.v,(-1.)*self.d)

    def __mul__(self,b):
        if isinstance(b,_Dual):return _Dual(self.v*b.v,self.d*b.v+self.v*b.d)
        return _Dual(self.v*b,self.d*b)
    __rmul__=__mul__

    def __truediv__(self,b):
        if isinstance(b,_Dual):
            v=self.v/b.v
            return _Dual(v,(self.d-v*b.d)/b.v)
        return _Dual(self.v/b,self.d/b)


def _sqrt(v):
    if isinstance(v,_Dual):
        q=_sqrt(v.v)
        return _Dual(q,v.d/(2.*q))
    return np.sqrt(v)


def _log1p(v):
    if isinstance(v,_Dual):return _Dual(_log1p(v.v),v.d/(1.+v.v))
    return np.log1p(v)


def _expm1(v):
    if isinstance(v,_Dual):
        q=_expm1(v.v)
        return _Dual(q,(1.+q)*v.d)
    return np.expm1(v)


def _transform(u,base,decode):
    # Factor the known spatial metric independently of the perturbation.
    xx,xy,xz,yy,yz,zz=base[4:]
    a=_sqrt(xx)
    b,c=xy/a,xz/a
    d2=yy-b*b
    d=_sqrt(d2)
    e=(yz-b*c)/d
    f2=zz-c*c-e*e
    f=_sqrt(f2)
    lapse,sx,sy,sz,X,B,C,Y,E,Z=u
    if decode:
        dx,dy,dz=_expm1(X),_expm1(Y),_expm1(Z)
        x,y,z=a*(1.+dx),d*(1.+dy),f*(1.+dz)
        gxx=xx*_expm1(2.*X)
        gxy=a*b*dx+x*B
        gxz=a*c*dx+x*C
        gyy=d2*_expm1(2.*Y)+B*(2.*b+B)
        gyz=d*e*dy+y*E+b*C+(c+C)*B
        gzz=f2*_expm1(2.*Z)+C*(2.*c+C)+E*(2.*e+E)
    else:
        X=.5*_log1p(X/xx)
        dx=_expm1(X)
        x=a*(1.+dx)
        B=(B-a*b*dx)/x
        C=(C-a*c*dx)/x
        Y=.5*_log1p((Y-B*(2.*b+B))/d2)
        dy=_expm1(Y)
        y=d*(1.+dy)
        E=(E-d*e*dy-b*C-(c+C)*B)/y
        Z=.5*_log1p((Z-C*(2.*c+C)-E*(2.*e+E))/f2)
        z=f*(1.+_expm1(Z))
    # beta_i gamma^{ij} beta_j = |L^{-1} beta|^2
    v1=sx/x
    v2=(sy-(b+B)*v1)/y
    v3=(sz-(c+C)*v1-(e+E)*v2)/z
    norm=v1*v1+v2*v2+v3*v3
    if decode:
        return norm-_expm1(2.*lapse),sx,sy,sz,gxx,gxy,gxz,gyy,gyz,gzz
    return .5*_log1p(norm-lapse),sx,sy,sz,X,B,C,Y,E,Z


def _check_signature(delta,base):
    """Test the rounded *stored components*, without a conditioning floor.

    A tiny positive lapse in ADM variables can be lost entirely in g00.
    The caller needs the packed Lorentzian tensor, not merely a finite exp.
    """
    g00,sx,sy,sz,xx,xy,xz,yy,yz,zz=delta+base
    a=np.sqrt(xx)
    b,c=xy/a,xz/a
    d=np.sqrt(yy-b*b)
    e=(yz-b*c)/d
    f=np.sqrt(zz-c*c-e*e)
    u=sx/a
    v=(sy-b*u)/d
    w=(sz-c*u-e*v)/f
    lapse2=u*u+v*v+w*w-g00
    if not np.all((lapse2>0.) & np.isfinite(lapse2)):
        raise ValueError('ADM signature not representable in packed components')


def _convert(delta,base,decode,jets=False):
    a,b=np.asarray(delta,float),np.asarray(base,float)
    if jets and (a.ndim<3 or b.ndim<2 or a.shape[:2]!=(2,10) or
                 a.shape[2]==0 or b.shape[1]!=a.shape[2]):
        raise ValueError('expected (2,10,1+d,...) and (10,1+d,...) jets')
    if not b.ndim or len(b)!=10 or np.any(b[1:4]!=0.) or (
        (np.any(b[0,0]!=-1.) or np.any(b[0,1:]!=0.)) if jets else np.any(b[0]!=-1.)):
        raise ValueError('expected packed ultrastatic background')
    if jets:
        # Singleton grid dimensions must go after the derivative axis.
        if b.ndim+1<a.ndim:
            b=b.reshape((*b.shape[:2],*(1,)*(a.ndim-b.ndim-1),*b.shape[2:]))
        def dual(q):return _Dual(q[0],q[1:])
        u=[_Dual(dual(v),dual(w)) for v,w in zip(a[0],a[1])]
        # Keep the value differential and time differential at the same
        # nesting depth. The reference has no time dependence.
        ref=[_Dual(dual(v),_Dual(0.,0.)) for v in b]
    else:
        if not a.ndim or len(a) not in (10,20):raise ValueError('expected 10 or 20 packed components')
        if b.ndim<a.ndim:b=b.reshape((10,*(1,)*(a.ndim-b.ndim),*b.shape[1:]))
        u=a if len(a)==10 else [_Dual(v,w) for v,w in zip(a[:10],a[10:])]
        ref=b
    try:
        with np.errstate(invalid='raise',divide='raise',over='raise'):
            out=_transform(u,ref,decode)
            if jets:
                def packed(q):return np.concatenate((np.asarray(q.v)[None],q.d),axis=0)
                result=np.array([[packed(q.v) for q in out],[packed(q.d) for q in out]])
            elif len(a)==10:result=np.stack(out)
            else:result=np.stack([q.v for q in out]+[q.d for q in out])
            if decode:
                if jets:_check_signature(result[0,:,0],b[:,0])
                else:_check_signature(result[:10],b)
    except FloatingPointError as exc:
        raise ValueError('invalid ADM metric or nonrepresentable signature') from exc
    if not np.isfinite(result).all():raise ValueError('nonfinite ADM transformation')
    return result


def encode(delta,base):
    """Pack (10,...) metric increments, optionally followed by ten time slopes."""
    return _convert(delta,base,False)


def decode(delta_adm,base):
    """Recover metric increments and optional slopes. base has shape (10,...)."""
    return _convert(delta_adm,base,True)


def solve_transpose(L,rhs):
    """Apply L^{-T}, with a packed lower triangular spatial coframe."""
    a,b,c,d,e,f=L
    z=rhs[2]/f
    y=(rhs[1]-e*z)/d
    return np.stack(((rhs[0]-b*y-c*z)/a,y,z))


def normal_frame(delta,base):
    """Decode lapse, upper shift and L without forming a rounded g00.

    For material quadrature only. Eulerian input nodes must have passed
    signature checks before encoding. Stored metric jets still use decode.
    """
    loga,r,s,t,X,B,C,Y,E,Z=delta
    xx,xy,xz,yy,yz,zz=base[4:]
    with np.errstate(invalid='raise',divide='raise',over='raise'):
        a=np.sqrt(xx)
        b,c=xy/a,xz/a
        d=np.sqrt(yy-b*b)
        e=(yz-b*c)/d
        f=np.sqrt(zz-c*c-e*e)
        alpha=np.exp(loga)
        a,b,c,d,e,f=L=(a*np.exp(X),b+B,c+C,d*np.exp(Y),e+E,f*np.exp(Z))
        u=r/a
        v=(s-b*u)/d
        w=(t-c*u-e*v)/f
        beta=solve_transpose(L,(u,v,w))
    if not np.all((alpha>0.) & np.isfinite(alpha)) or not np.isfinite(beta).all():
        raise ValueError('invalid ADM normal frame')
    return alpha,beta,L


def encode_jets(delta,base):
    """Transform (2,10,1+d,...) jets. First axis = value and time slope.

    Third axis = value and d spatial derivatives. base has (10,1+d,...).
    """
    return _convert(delta,base,False,True)


def decode_jets(delta_adm,base):
    """Inverse of encode_jets, including mixed space-time derivatives."""
    return _convert(delta_adm,base,True,True)
