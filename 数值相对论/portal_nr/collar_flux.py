"""Conservative stress evolution in a synchronous comoving portal collar.

Coordinates and densities here are in h units, as in solver.py. The
unchanged elastic action supplies all six spatial stresses at every stage.
The four densitized time components can follow their covariant conservation
equations for comparison. The preferred opt-in startup method uses only
their derivatives in the acceleration probe, never in the physical source.
This experimental fixed-grid mode does not participate in atlas exchange
or a pending subcycle, which would require synchronous flux registers.
"""
import numpy as np

if __package__:
    from . import geometry,compatible_flux,tangent,control,subcycle
    from .solver import cp
else:
    import geometry,compatible_flux,tangent,control,subcycle
    from solver import cp


_SOURCE=r"""
extern "C" __global__ void inject(double *stress,const double *rest,double *state,
                                  const double *rate,double *direct,int init,double dt){
    int k=blockDim.x*blockIdx.x+threadIdx.x;
    if(k>=4*GN)return;
    double ref=rest[k/Z];
    if(init==2){stress[k]=ref+(state[k]+dt*rate[k]);return;}
    double d=stress[k]-ref;
    direct[k]=d;
    if(init)state[k]=d;
    else stress[k]=ref+state[k];
}

__device__ bool inverse(const double g[4][4],double b[4][4]);
// The independent tangent residual only contracts T with g^{0a}. Its
// projected derivative needs the four S^{0a}, independent of dS^{ij}/dt.
// Construct a covariant representative of exactly this contraction.
extern "C" __global__ void projected(const double *bg,const double *U,
    const double *state,const double *rate,double dt,double *out,int *fail){
    int k=blockDim.x*blockIdx.x+threadIdx.x;
    if(k>=GN)return;
    int t=k/Z;
    double g[4][4],S[4],W[4];
    int l=0;
    #pragma unroll
    for(int i=0;i<4;i++){
        S[i]=bg[(30+i)*NX*NY+t]+(state[i*GN+k]+dt*rate[i*GN+k]);
        #pragma unroll
        for(int j=i;j<4;j++,l++)g[i][j]=g[j][i]=bg[l*NX*NY+t]+U[l*GN+k];
    }
    double b[4][4];
    if(!inverse(g,b)){atomicCAS(fail,0,1);return;}
    double D=g[1][1]*(g[2][2]*g[3][3]-g[2][3]*g[2][3])
            -g[1][2]*(g[1][2]*g[3][3]-g[1][3]*g[2][3])
            +g[1][3]*(g[1][2]*g[2][3]-g[1][3]*g[2][2]);
    double scale=sqrt(-b[0][0]/D);
    #pragma unroll
    for(int i=0;i<4;i++){
        W[i]=0.;
        #pragma unroll
        for(int j=0;j<4;j++)W[i]+=g[i][j]*S[j];
    }
    l=0;
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=i;j<4;j++,l++)
        out[l*GN+k]=scale*((W[i]-g[0][i]*S[0])*g[0][j]+g[0][i]*W[j]);
}

__device__ bool inverse(const double g[4][4],double b[4][4]){
    double a=g[1][1],c=g[1][2],d=g[1][3],e=g[2][2],f=g[2][3],h=g[3][3];
    double A=e*h-f*f,B=d*f-c*h,C=c*f-d*e,det=a*A+c*B+d*C;
    if(!(a>0. && a*e>c*c && det>0.))return false;
    b[1][1]=A/det; b[2][2]=(a*h-d*d)/det; b[3][3]=(a*e-c*c)/det;
    b[1][2]=b[2][1]=B/det; b[1][3]=b[3][1]=C/det;
    b[2][3]=b[3][2]=(c*d-a*f)/det;
    double s=g[0][0],v[4];
    #pragma unroll
    for(int i=1;i<4;i++){
        v[i]=b[i][1]*g[0][1]+b[i][2]*g[0][2]+b[i][3]*g[0][3];
        s-=g[0][i]*v[i];
    }
    if(!(s<0. && isfinite(s)))return false;
    b[0][0]=1./s;
    #pragma unroll
    for(int i=1;i<4;i++){
        b[0][i]=b[i][0]=-v[i]/s;
        #pragma unroll
        for(int j=i;j<4;j++)b[j][i]=b[i][j]=b[i][j]+v[i]*v[j]/s;
    }
    return true;
}

extern "C" __global__ void conservation(const double *bg,const double *xy,
                  const double *U,const double *stress,const double *rest,
                  const double *state,double *rate,int *fail){
    int k=blockDim.x*blockIdx.x+threadIdx.x;
    if(k>=GN)return;
    const int z=k%Z,x=k/(NY*Z),y=k/Z%NY,t=k/Z;
    if(x==0 || x==NX-1 || y==0 || y==NY-1){
        for(int l=0;l<7;l++)rate[k+l*GN]=0.;
        return;
    }
    const int p[4]={0,NY*Z,Z,(z==Z-1?1-Z:1)};
    const int m[4]={0,-NY*Z,-Z,(z==0?Z-1:-1)};
    double xp=xy[x+1]-xy[x],xm=xy[x]-xy[x-1];
    double yp=xy[NX+y+1]-xy[NX+y],ym=xy[NX+y]-xy[NX+y-1];
    double c[4]={0.,1./(xp+xm),1./(yp+ym),.5/DZ};
    double plus[4]={0.,c[1]*xm/xp,c[2]*ym/yp,c[3]};
    double minus[4]={0.,c[1]*xp/xm,c[2]*yp/ym,c[3]};
    double g[4][4],dg[4][4],b[4][4],S[4][4],delta[4][4];
    double d[4][4][4],d0[4][4][4],div[4]={};
    const int slot[4][4]={{0,1,2,3},{1,4,5,6},{2,5,7,8},{3,6,8,9}};
    #define REF(l) bg[(l)*NX*NY+t]
    #define DENS(l,off) ((l)<4 ? state[(l)*GN+k+(off)] : \
        stress[(l)*GN+k+(off)]-rest[(l)*NX*NY+(k+(off))/Z])
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=i;j<4;j++){
        int l=slot[i][j];
        const double *u=U+l*GN+k;
        dg[i][j]=dg[j][i]=u[0];
        g[i][j]=g[j][i]=u[0]+REF(l);
        delta[i][j]=delta[j][i]=DENS(l,0);
        S[i][j]=S[j][i]=REF(l+30)+delta[i][j];
        d[0][i][j]=d[0][j][i]=u[10*GN];
        d0[0][i][j]=d0[0][j][i]=0.;
        #pragma unroll
        for(int a=1;a<4;a++){
            d[a][i][j]=d[a][j][i]=plus[a]*(u[p[a]]-u[0])+minus[a]*(u[0]-u[m[a]]);
            d0[a][i][j]=d0[a][j][i]=a==3 ? 0. : REF(l+10*a);
        }
    }
    if(!inverse(g,b)){atomicCAS(fail,0,1);return;}
    #pragma unroll
    for(int i=0;i<4;i++)for(int a=1;a<4;a++){
        int l=slot[i][a];
        div[i]+=c[a]*(DENS(l,p[a])-DENS(l,m[a]));
    }
    // Gamma*S - Gamma0*S0 = g^-1 (dL*S + L0*dS - dg*(Gamma0*S0)).
    // This form never subtracts two large connection sources at rest.
    double low[4];
    #pragma unroll
    for(int l=0;l<4;l++){
        double r=0.;
        #pragma unroll
        for(int i=0;i<4;i++){
            r-=dg[l][i]*REF(40+i);
            #pragma unroll
            for(int j=0;j<4;j++){
                r+=(d[i][l][j]-.5*d[l][i][j])*S[i][j];
                r+=(d0[i][l][j]-.5*d0[l][i][j])*delta[i][j];
            }
        }
        low[l]=r;
    }
    #pragma unroll
    for(int a=0;a<4;a++){
        double f=-div[a];
        #pragma unroll
        for(int i=0;i<4;i++)f-=b[a][i]*low[i];
        rate[k+a*GN]=f;
        if(!isfinite(f))atomicCAS(fail,0,9);
        if(a>0)rate[k+(a+3)*GN]=delta[a][a];
    }
}
"""


def background(s):
    q=s.mesh
    g,p=geometry.metric(q.x[:,None],q.y[None,:],q.D)
    inv=np.linalg.inv(g.transpose(2,3,0,1)).transpose(2,3,0,1)
    table=dict(zip(s.gravity_names,s.bg.get()))
    S=np.zeros_like(g)
    for i,j in zip(*np.triu_indices(4)):
        S[i,j]=S[j,i]=table['vol']*table.get(f'upbar{i}{j}',0.)
    d=np.zeros((4,4,4,q.nx,q.ny))
    d[1:3]=p
    L=.5*(d.swapaxes(0,1)+d.transpose(1,2,0,3,4)-d)
    conn=np.einsum('ki...,iab...,ab...->k...',inv,L,S,optimize=True)
    tri=np.triu_indices(4)
    return np.concatenate((g[tri],p[0][tri],p[1][tri],S[tri],conn))


class CollarFlux:
    """State has four density variations and three integrated spatial stresses."""
    def __init__(self,s,*,compatible=True,state=None,direction_only=False):
        q=self.q=s.mesh
        if not (s.adm and q.graded and q.info.get('rim') and 'atlas' not in q.info):
            raise ValueError('requires an isolated graded ADM collar')
        self.operator=compatible_flux.CollarOperator(q)
        self.compatible=compatible
        self.direction_only=direction_only
        self.bg=cp.asarray(background(s))
        module=cp.RawModule(code=q.header+_SOURCE)
        self.inject=module.get_function('inject')
        self.conservation=module.get_function('conservation')
        self.projected=module.get_function('projected')
        shape=(7,*q.shape)
        if state is not None and (state.shape!=shape or state.dtype!=np.float64):
            raise ValueError('invalid conserved collar state')
        self.state=cp.zeros(shape) if state is None else cp.array(state,order='C',copy=True)
        self.initial=state is None
        self.rate=cp.empty_like(self.state)
        self.direct=cp.empty((4,*q.shape))
        self.history=cp.zeros_like(self.state)

    def stage(self,s):
        if s.mesh is not self.q:
            raise ValueError('conserved state cannot follow an untransferred regrid')
        s.launch(self.inject,4*self.q.gn,(s.T,s.restT,self.state,self.rate,self.direct,
                                         np.int32(self.initial or self.direction_only),np.float64(0.)))
        self.initial=False
        s.launch(self.conservation,self.q.gn,(self.bg,self.operator.xy,s.U,s.T,s.restT,
                                              self.state,self.rate,s.fail))
        if self.compatible:
            compatible_flux.match_energy(self.rate[0],self.state[4:],None,operator=self.operator)

    def predict(self,z,dt):
        """Supply the initial tangent probe with the same conserved source."""
        z.launch(self.inject,4*self.q.gn,(z.T,z.restT,self.state,self.rate,self.direct,
                                         np.int32(2),np.float64(dt)))

    def project(self,z,dt):
        z.launch(self.projected,self.q.gn,(self.bg,z.U,self.state,self.rate,np.float64(dt),z.T,z.fail))

    def advance(self,dt,a,b):
        first=4 if self.direction_only else 0
        tangent.axpy(self.rate[first:],self.history[first:],self.history[first:],dt,a)
        tangent.axpy(self.state[first:],self.history[first:],self.state[first:],1.,b)


class CollarEvolution:
    """One synchronized RK3 path for v9, v10 and the conservative comparison.

    The default is v10. startup_only=True uses matched stress derivatives
    only for the first three steps. direction_only=True extends this
    approximation to the entire run. The source replacement experiment
    requires explicit conservative=True and neither of those two options.
    """
    def __init__(self,local,*,conservative=None,compatible=True,split=True,state=None,
                 direction_only=False,startup_only=False):
        s=local.s
        if local.pending or 'atlas' in s.mesh.info:
            raise ValueError('need synchronous collar')
        self.local=local
        self.s=s
        self._prepared=False
        self.startup_only=startup_only
        if startup_only:direction_only=True
        if conservative is None:conservative=direction_only
        if state is not None and not conservative:
            raise ValueError('conserved state supplied without the conservation operator')
        if direction_only and not (conservative and split):
            raise ValueError('directional stress estimator requires the split controller')
        self.flux=CollarFlux(s,compatible=compatible,state=state,
                             direction_only=direction_only) if conservative else None
        self.controller=(tangent.Tangent.split(s,conserved=self.flux,startup_only=startup_only)
                         if split else None)
        self.rk=[cp.zeros_like(a) for a in (s.U,s.M)]

    def prepare(self,*,resume=False,terminal=False):
        s=self.s
        if self._prepared:raise RuntimeError('already prepared a synchronized stage')
        if self.startup_only and len(self.controller.knots)==self.controller.order:
            # The next accepted sample completes the four-point interpolant.
            # No flux stage or pressure history is needed from here on.
            self.flux=None
            self.controller.conserved=None
        self.local.stage(check=True,conserved=self.flux)
        s._check('synchronized collar')
        if self.controller and not terminal:
            self.controller.correct(report=True)
            f=s.feedback
            s.launch(f.accel,s.mesh.gn,(s.bg,s.U,s.Gacc,f.peak))
            s.force_stats['frame_accel']=float(f.peak.max().get())/s.dt
        d={}
        control.prepare(self.local,d,resume)
        self._prepared=not terminal
        return d

    def advance(self,limit):
        """Advance after prepare(), capped at limit in tau units."""
        s=self.s
        if not self._prepared:raise RuntimeError('prepare a synchronized stage first')
        if not limit>0:raise ValueError('need a positive step limit')
        self._prepared=False
        self.local.change_dt(min(s.dt,limit))
        for a,b,c in subcycle.RK:
            if c:
                s.stage(offset=c*s.dt,check=True,conserved=self.flux)
                s._check('collar stage')
                if self.controller:
                    self.controller.correct(offset=c*s.dt)
            for y,k,r in zip((s.U,s.M),(s.Gacc,s.Macc),self.rk):
                tangent.axpy(k,r,r,1.,a)
                tangent.axpy(y,r,y,1.,b)
            if self.flux:
                self.flux.advance(s.dt,a,b)
        s._check('collar RK')
        s.step+=1
        times=s.mesh.info['times']
        times.append(times[-1]+s.dt)
