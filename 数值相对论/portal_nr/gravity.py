"""Generalized harmonic Einstein equations, relative to the portal background.
Generate scalar CUDA expressions to avoid array indexing in contractions.
"""
import itertools
import numpy as np
if __package__:
    from . import geometry
else:
    import geometry

I=range(4)
pairs=[(a,b) for a in I for b in range(a,4)]
def background(x,y,D,graded=False,*,contravariant=False):
    # 2-D coefficient table, independent of phi. Only second derivatives
    # of the *known* metric are differenced, from its analytic first derivatives.
    g,p=geometry.metric(x[:,None],y[None,:],D)
    nx,ny=g.shape[-2:]
    inv=np.linalg.inv(g.transpose(2,3,0,1)).transpose(2,3,0,1)
    dg=np.zeros((4,4,4,nx,ny))
    dg[1:3]=p
    dd=np.zeros((4,4,4,4,nx,ny))
    for a,coords in enumerate([x,y],1):
        dd[a]=np.gradient(dg,coords,axis=a+2,edge_order=2)
    dd=(dd+dd.swapaxes(0,1))*.5
    def lower(P):
        return (P.transpose(1,0,2,3,4)+P.transpose(1,2,0,3,4)-P)*.5
    def raise_first(m,v):
        return np.einsum('fa...,abc...->fbc...',m,v)
    gam=raise_first(inv,lower(dg))
    dgam=np.zeros_like(dd)
    for a in (1,2):
        dgam[a]=raise_first(inv,lower(dd[a])-raise_first(dg[a],gam))
    ric=(np.einsum('aamn...->mn...',dgam)-np.einsum('nama...->mn...',dgam)
         +np.einsum('aak...,kmn...->mn...',gam,gam)
         -np.einsum('ank...,kam...->mn...',gam,gam))
    # Physical continuum stress, independently of the discrete reference Ricci.
    C,Z=np.cos(x[:,None]),np.cos(y[None,:])
    inside=(np.abs(x[:,None])<=np.pi/2+1.e-12)&(np.abs(y[None,:])<=np.pi/2+1.e-12)
    b=np.pi/2-C
    J,T=C/b,C*Z/(D+b*Z)
    pressure=(-J*T,T,J)
    tbar=np.zeros_like(g)
    for i,v in enumerate((-sum(pressure),*pressure)):
        tbar[i,i]=np.where(inside,abs(g[i,i])*v,0.)
    sbar=tbar-.5*g*np.einsum('ab...,ab...->...',inv,tbar)
    if contravariant:
        raised=np.einsum('iaxy,abxy,jbxy->ijxy',inv,tbar,inv,optimize=True)
    table={}
    def add(name,v):
        if np.any(v): table[name]=v
    add('vol',np.sqrt(-np.linalg.det(g.transpose(2,3,0,1))))
    for a,b in pairs:
        add(f'r{a}{b}',g[a,b])
        if contravariant:add(f'upbar{a}{b}',raised[a,b])
        else:add(f't{a}{b}',tbar[a,b])
        add(f'e{a}{b}',ric[a,b]-sbar[a,b])
        for i in I:
            add(f'gr{i}{a}{b}',dg[i,a,b])
            add(f'c0{i}{a}{b}',gam[i,a,b])
            for j in (1,2):
                if i<=j: add(f'grr{i}{j}{a}{b}',dd[i,j,a,b])
                add(f'c{j}{i}{a}{b}',dgam[j,i,a,b])
    if graded:
        # Two positive slopes form each nonuniform first difference.
        # The Hessian uses the difference of slopes over the dual cell.
        for a,axis in enumerate((x,y),1):
            h=np.diff(axis)
            hm,hp=np.r_[h[0],h],np.r_[h,h[-1]]
            ap,am=hm/hp/(hp+hm),hp/hm/(hp+hm)
            lp,lm=2./hp/(hp+hm),2./hm/(hp+hm)
            # M=(hp+hm)/2, C=(u+ - u-)/(2M), G=mean of the two slopes.
            # C is skew in nodal volumes, and grad(G) transports slopes
            # skewly in edge volumes. Merely squaring the interpolating
            # first difference D is unstable at repeated spacing jumps.
            # Four off-diagonal weights of CG - Lap. On a uniform grid
            # this is h^2 Lap^2/4. C+G-2D = 3(hp-hm)Lap/4.
            cp2=.5/((hp+hm)*np.r_[hp[1:],hp[-1]])
            cm2=.5/((hp+hm)*np.r_[hm[0],hm[:-1]])
            cp1=-.75*lp-cp2
            cm1=-.75*lm-cm2
            for k,v in dict(ap=ap,am=am,lp=lp,lm=lm,
                            wp=cp1,wm=cm1,wpp=cp2,wmm=cm2,wa=.75*(hp-hm),
                            invh=1./np.minimum(hp,hm)).items():
                table[k+str(a)]=np.broadcast_to(v[:,None] if a==1 else v[None,:],(nx,ny))
    return table


def _mixed_shift(weight,pos):
    """Frozen C_i G_j + G_i C_j on a tensor grid, minus the old 2 D_i D_j.

    theta=w*3*(hp-hm)/4.  Relative to D, C adds (2/3)theta*Lap
    and G adds (1/3)theta*Lap. Work on mixed corner differences, so
    neither curvature of the background nor shift derivatives enter.
    """
    blocks=[]
    axes={1:('X','-X'),2:('Y','-Y'),3:('zp','zm')}
    for i,j in ((1,2),(1,3),(2,3)):
        coeff=[]
        terms=[]
        for a,x in zip('pm',axes[i]):
            for b,y in zip('pm',axes[j]):
                di=f'ap{i}' if a=='p' else f'(-am{i})'
                dj=('(.5*sz)' if b=='p' else '(-.5*sz)') if j==3 else (
                    f'ap{j}' if b=='p' else f'(-am{j})')
                li=f'theta{i}*l{a}{i}'
                expr=f'{li}*{dj}'
                if j!=3:
                    expr+=f'+theta{j}*l{b}{j}*({di}+(4./9.)*{li})'
                coeff.append(f'const double mix{a}{b}={expr};')
                terms.append(f'mix{a}{b}*((V(l,({x})+({y}))-V(l,{x}))-(V(l,{y})-c))')
        active=f'theta{i}!=0.'+(f' || theta{j}!=0.' if j!=3 else '')
        blocks.append(f'''
 if(({active}) && beta{i}*beta{j}!=0.){{
   {' '.join(coeff)}
   #pragma unroll 1
   for(int l=0;l<10;l++){{
      const double c=V(l,0);
      acc[{pos}]-={weight}*beta{i}*beta{j}*({'+'.join(terms)});
   }}
 }}''')
    return '\n'.join(blocks)


def _shift_update(graded,indexed,cartesian,normal_halo=False):
    """Blend W with a normal-frame spatial symbol, keeping u_t as the DOF.

    For each axis i set rho = beta_i^2/(alpha^2 gamma^ii) (no sum, upper
    shift components). The code's beta is minus the ADM shift. At full
    weight replace the diagonal shift Laplacian by CG, and the corresponding
    time-space term 2D by C+G. Compose mixed shifts with the same two
    operators. Never act on the reference metric or on a coefficient.
    """
    pos='(l+10)*count+p' if cartesian else '(l+10)*GN+k'
    weight='(mode==2 ? -.125*dt : dt)' if indexed else 'dt'
    code=['double theta1=0.,theta2=0.;'] if graded else []
    for a,p,m,h in ((1,'X','-X','sx'),(2,'Y','-Y','sy'),(3,'zp','zm','sz')):
        pp,mm=f'2*{p}',f'2*{m}'
        if a==3 and not cartesian:
            pp,mm='(z>=Z-2 ? 2-Z : 2)','(z<2 ? Z-2 : -2)'
        edge=''
        right,left=f'V(l,{pp})',f'V(l,{mm})'
        if a<3 and not cartesian:
            coord='xy'[a-1]
            size='NX' if a==1 else 'NY'
            # Preserve the narrow W stencil for every subsonic normal. A
            # tilted cone needs one additional, time-matched exterior value.
            if normal_halo:
                offset,extent,tangent=('0','NY','y') if a==1 else ('2*NY','NX','x')
                edge=f'''
 const bool lo={coord}==1,hi={coord}=={size}-2;
 const int nh=2*(NX+NY)*Z;
 const int slot=({offset}+(hi?{extent}:0)+{tangent})*Z+z;
 if((lo||hi) && !(b{a}{a}>0.) && halo[10*nh+slot]!=1.){{
   atomicCAS(fail,0,16);return;
 }}
 if(!(lo||hi) || !(b{a}{a}>0.))'''
                right=f'(hi?halo[l*nh+slot]:{right})'
                left=f'(lo?halo[l*nh+slot]:{left})'
            else:
                edge=f'''
 if({coord}==1 || {coord}=={size}-2){{
   if(!(b{a}{a}>0.))atomicCAS(fail,0,16);
 }} else'''
        transport=theta=''
        if graded and a<3:
            theta=f'theta{a}=w*wa{a};'
            corr=f'''wp{a}*(V(l,{p})-c)+wm{a}*(V(l,{m})-c)
                     +wpp{a}*({right}-c)+wmm{a}*({left}-c)'''
            transport=f'''if(wa{a}!=0.){{
       const double v=V(l+10,0);
       acc[{pos}]-={weight}*w*beta{a}*wa{a}*(lp{a}*(V(l+10,{p})-v)+lm{a}*(V(l+10,{m})-v));
     }}'''
        else:
            corr=f'''(.25*{h}*{h})*((V(l,{pp})-c)+(V(l,{mm})-c)
                        -4.*((V(l,{p})-c)+(V(l,{m})-c)))'''
        # The test uses positive quantities and avoids a division for
        # weak fields. Full normal form before the coordinate cone tips.
        code.append(f'''
{{
 const double v2=beta{a}*beta{a};
 const double speed2=(b{a}{a}-beta{a}*b0{a})*(-1./b00);
 if(v2>.25*speed2){{{edge} {{
   const double r=2.*(v2/speed2-.25);
   const double w=r>=1. ? 1. : r*r*(3.-2.*r);
   {theta}
   const double strength={weight}*w*v2;
   #pragma unroll 1
   for(int l=0;l<10;l++){{
     const double c=V(l,0);
     acc[{pos}]-=strength*({corr});
     {transport}
   }}
 }}
 }}
}}''')
    if graded:code.append(_mixed_shift(weight,pos))
    return '\n'.join(code)


def _frame_rate():
    """Frobenius norm of dg/dtau in the *current* orthonormal normal frame.

    The timelike row is (1,-shift)/alpha. Form the other three by solving
    L X = I, gamma = L L^T. Transform the derivative, not the frame itself.
    A sum of squares avoids cancellation in contractions with a Lorentzian g.
    """
    return r'''
#ifdef TRACK_CFL
 if(measure_cfl){
   const double a=sqrt(g11), b=g12/a, c=g13/a;
   const double d=sqrt(g22-b*b), e=(g23-b*c)/d, f=sqrt(g33-c*c-e*e);
   const double x1=V(14,0)/(a*a);
   const double x2=(V(15,0)/a-b*x1)/d;
   const double x3=(V(16,0)/a-c*x1-e*x2)/f;
   const double y2=(V(17,0)-b*(b*x1+2.*d*x2))/(d*d);
   const double y3=((V(18,0)-b*V(16,0)/a)/d-c*x2-e*y2)/f;
   const double z3=(V(19,0)-c*(c*x1+2.*(e*x2+f*x3))-e*(e*y2+2.*f*y3))/(f*f);
   const double r1=V(11,0)+beta1*V(14,0)+beta2*V(15,0)+beta3*V(16,0);
   const double r2=V(12,0)+beta1*V(15,0)+beta2*V(17,0)+beta3*V(18,0);
   const double r3=V(13,0)+beta1*V(16,0)+beta2*V(18,0)+beta3*V(19,0);
   const double t1=r1/a,t2=(r2-b*t1)/d,t3=(r3-c*t1-e*t2)/f;
   const double tt=monitor[3*GN+k];
   const double norm2=tt*tt+x1*x1+y2*y2+z3*z3+
                      2.*(x2*x2+x3*x3+y3*y3-b00*(t1*t1+t2*t2+t3*t3));
   monitor[4*GN+k]=isfinite(norm2)?sqrt(norm2):1./0.;
 }
#endif
'''


def source(names,indexed=False,cartesian=False,*,cone_only=False,normal_halo=False,moving=False):
    if moving and (not cartesian or indexed):
        raise ValueError('the moving vacuum operator needs a Cartesian grid')
    if cone_only and not cartesian:raise ValueError('standalone cone probe requires a Cartesian patch')
    graded='ap1' in names
    body=[r'''
extern "C" __global__ void gravity(const double * __restrict__ bg,
 const double * __restrict__ u, double* __restrict__ acc, double * __restrict__ matter,
 const double * __restrict__ refstress,double dt,double coeff,double damping,
 double * __restrict__ monitor, int *fail, int check){
 int k=blockIdx.x*blockDim.x+threadIdx.x;
 if(k>=GN) return;
 int ix=k/Z, x=ix/NY, y=ix%NY,z=k%Z;
 const int X=NY*Z,Y=Z,zm=z==0?Z-1:-1,zp=z==Z-1?1-Z:1;
 const double sx=1./DX,sy=1./DY,sz=1./DZ;
 #define V(i,j) u[(i)*GN+k+(j)]
''']
    if cartesian:
        if names:raise ValueError('Cartesian vacuum uses analytic Minkowski background')
        body[0]=r'''
extern "C" __global__ void gravity(const int *sites, const double *u, double *acc,
 double dt, double coeff, double damping, double *monitor, int *fail,
 int GN, int count, int width, double sx) {
 int p=blockIdx.x*blockDim.x+threadIdx.x;
 if(p>=count)return;
 int k=sites[p];
 const int X=width*width,Y=width,zm=-1,zp=1;
 const double sy=sx,sz=sx;
 #define V(i,j) u[(i)*GN+k+(j)]
'''
    if indexed:
        if not graded or cartesian:raise ValueError('subcycling requires the graded collar')
        # Each selected xy row owns the entire periodic z circle.
        body[0]=body[0].replace('int check){','int check,const int *rows,int count,int mode){').replace(
            'if(k>=GN) return;', 'if(k>=count) return; k=rows[k/Z]*Z+k%Z;')
    if moving:
        body[0]=body[0].replace('int width, double sx)', 'int width, double sx,int nz,double sz,const double *map)').replace(
            'const int X=width*width,Y=width','const int X=width*nz,Y=nz').replace(
            'const double sy=sx,sz=sx;', 'const double sy=sx;')
    # Bit 1 is only set on a synchronized, rescalable first RHS. All
    # actual RK stages (including every indexed stage) keep the hard bound.
    if cone_only:
        body.append('const bool measure_cfl=true;')
    elif indexed or cartesian:
        body.append('const bool measure_cfl=false;')
    else:
        body.append('const bool measure_cfl=(check&2)!=0,stress_only=(check&4)!=0; check&=1;')
    dynamic='gwin' in names
    if dynamic:
        body[0]=body[0].replace('int check','double gauge_rate,double gauge_slope,int check')
    if normal_halo:
        if not graded or cartesian:raise ValueError('normal halo requires a graded collar')
        body[0]=body[0].replace('int check','const double * __restrict__ halo,int check')
    def var(name,expr):
        body.append(f'const double {name}={expr};')
        return name
    for n,name in enumerate(names):
        var(name,f'bg[{n}*NX*NY+ix]')
    if graded:
        body[0]=body[0].replace('const double sx=1./DX,sy=1./DY,sz=1./DZ;', 'const double sz=1./DZ;')
        var('sx','invh1')
        var('sy','invh2')
    def bg(name):
        if cartesian and name in ('r00','r11','r22','r33'):
            return '(-1.)' if name=='r00' else '1.'
        return name if name in names else '0.'
    def sym(i,j):return f'{min(i,j)}{max(i,j)}'
    def S(it):
        l=[v for v in it if v!='0.']
        return '('+'+'.join(l)+')' if l else '0.'
    def P(*items):return '0.' if '0.' in items else '*'.join(items)
    def at(m,*a):
        return m.get((*a[:-2],min(a[-2:]),max(a[-2:])), '0.')
    G,B,d,A,L,W,db={}, {}, {}, {}, {}, {}, {}
    directions=[(1,'X','-X','sx'),(2,'Y','-Y','sy'),(3,'zp','zm','sz')]
    for l,(i,j) in enumerate(pairs):
        G[i,j]=var(f'g{i}{j}',f'V({l},0)+{bg(f"r{i}{j}")}')
    def det(rows,cols):
        if len(rows)==1: return at(G,rows[0],cols[0])
        return S(P('(-1.)' if j%2 else '1.',at(G,rows[0],c),det(rows[1:],cols[:j]+cols[j+1:])) for j,c in enumerate(cols))
    minor={}
    for i,j in pairs:
        minor[i,j]=var(f'm{i}{j}',('-' if (i+j)%2 else '')+det([r for r in I if r!=i],[c for c in I if c!=j]))
    var('mdet','-'+S(P(at(G,0,j),minor[0,j]) for j in I))
    invname='lab' if moving else 'b'
    for i,j in pairs:
        B[i,j]=var(f'{invname}{i}{j}',f'-m{i}{j}/mdet')
    if moving:
        # Tensor components and GH connections use the same inertial frame
        # throughout the exterior. Only the differential operator and the
        # slice normal involve the moving computational coordinates.
        body.append(r'''
 const double *r=map+10*(k%nz);
 const double it=r[0],iz=r[1],wt=r[2],wz=r[3];
 const double b00=it*it*lab00+2*it*iz*lab03+iz*iz*lab33;
 const double b01=it*lab01+iz*lab13,b02=it*lab02+iz*lab23;
 const double b03=it*wt*lab00+(it*wz+iz*wt)*lab03+iz*wz*lab33;
 const double b11=lab11,b12=lab12,b22=lab22;
 const double b13=wt*lab01+wz*lab13,b23=wt*lab02+wz*lab23;
 const double b33=wt*wt*lab00+2*wt*wz*lab03+wz*wz*lab33;
 const double ct=b00*r[4]+2*b03*r[5]+b33*r[6];
 const double cw=b00*r[7]+2*b03*r[8]+b33*r[9];
 ''')
    body.append(r'''
 if(!(mdet>0. && b00<0. && g11>0. && g11*g22>g12*g12)){
    atomicCAS(fail,0,1);return;
 }
 const double alpha=1./sqrt(-b00);
 const double root=sqrt(mdet);
 const double beta1=b01/b00,beta2=b02/b00,beta3=b03/b00;
 const double sigma2=(b11-beta1*b01)*sx*sx+(b22-beta2*b02)*sy*sy+(b33-beta3*b03)*sz*sz+
       2.*(fabs(b12-beta1*b02)*sx*sy+fabs(b13-beta1*b03)*sx*sz+fabs(b23-beta2*b03)*sy*sz);
 const double courant=dt*(fabs(beta1)*sx+fabs(beta2)*sy+fabs(beta3)*sz+alpha*sqrt(sigma2));
 if(!(courant>0. && isfinite(courant) && (measure_cfl || courant<=.65))){
#ifdef TRACK_CFL_EVENT
    if(atomicCAS(fail,0,10)==0){
       fail[1]=k; fail[2]=1;
       ((double*)(fail+4))[0] = courant;
       ((double*)(fail+4))[1]=dt;
    }
    return;
#else
    atomicCAS(fail,0,10);return;
#endif
 }
#ifdef TRACK_CFL
  monitor[GN+k]=courant;
#endif
''')
    if cone_only:
        return '\n'.join(body+['monitor[p]=courant;', '#undef V','}'])
    if indexed:
        # Enforce actual coarse CFL above. Report in common small-step units.
        body[-1]=body[-1].replace('monitor[GN+k]=courant;',
                'monitor[GN+k]=(mode==1 || mode==2) ? .5*courant : courant;')
    if dynamic:
        # r=-g^00. dr/r = -g^00 (1,-beta)^i (1,-beta)^j dg_ij,
        # where beta is the ADM shift (opposite to the kernel convention).
        body.append(r'''
#ifdef TRACK_CFL
 monitor[2*GN+k]=-b00;
 monitor[3*GN+k]=fabs(b00*(V(10,0)+
   beta1*(2.*V(11,0)+beta1*V(14,0)+2.*(beta2*V(15,0)+beta3*V(16,0)))+
   beta2*(2.*V(12,0)+beta2*V(17,0)+2.*beta3*V(18,0))+
   beta3*(2.*V(13,0)+beta3*V(19,0))));
#endif
''')
        if not indexed:body.append(_frame_rate())
    if indexed:
        body.append('if(mode==3 && !check)return;')
    t={}
    vacuum_start=len(body)
    adjoint='upbar00' in names
    for l,(i,j) in enumerate(pairs):
        # In the vacuum predictor, matter holds dense-output data.
        prefix='(mode==1 || mode==2) ? 0. : ' if indexed else ''
        static=bg(('upbar' if adjoint else 't')+f'{i}{j}')
        t[i,j]=var(('tu' if adjoint else 'T')+f'{i}{j}',
                   prefix+f'(matter[{l}*GN+k]-refstress[{l}*NX*NY+ix]+vol*{static})/root')
    if adjoint:
        # The sampled degree of freedom is covariant g_ab. Its action
        # derivative is a contravariant density. Lower BOTH indices here,
        # with the receiving metric, after summing the two signed phases.
        mixed={(i,j):var(f'tmix{i}{j}',S(P(at(G,i,k),at(t,k,j)) for k in I))
               for i in I for j in I}
        t={(i,j):var(f'T{i}{j}',S(P(mixed[i,k],at(G,k,j)) for k in I)) for i,j in pairs}
    body.append('if(check){')
    for l,(i,j) in enumerate(pairs):
        body.append(f'matter[{l}*GN+k]=T{i}{j};')
    body.append('}')
    if not (indexed or cartesian):
        # A rim insertion needs covariant stress before the Cartesian
        # boundary data for the rebuilt mesh exist. No RK stage is armed.
        body.append('if(stress_only)return;')
    # Finite outer boundary. Advect coordinate time derivatives along
    # outgoing normal null characteristics. Corners use the normal bisector.
    body.append(r'''
 if(x==0||x==NX-1||y==0||y==NY-1){
   double nx=(x==0?-1.:(x==NX-1?1.:0.)),ny=(y==0?-1.:(y==NY-1?1.:0.));
   double dx=b01/b00,dy=b02/b00,dz=b03/b00;
   double sn=(nx*b01+ny*b02)/b00;
   double rx=b11*nx+b12*ny-b01*sn,ry=b12*nx+b22*ny-b02*sn,rz=b13*nx+b23*ny-b03*sn;
   double f=alpha/sqrt(rx*nx+ry*ny);
   dx+=rx*f;dy+=ry*f;dz+=rz*f;
   for(int l=0;l<10;l++){
     int v=l+10;
     double a=nx!=0?nx*(3*V(v,0)-4*V(v,-int(nx)*X)+V(v,-2*int(nx)*X)):V(v,X)-V(v,-X);
     double b=ny!=0?ny*(3*V(v,0)-4*V(v,-int(ny)*Y)+V(v,-2*int(ny)*Y)):V(v,Y)-V(v,-Y);
     double c=V(v,zp)-V(v,zm);
     acc[l*GN+k]=coeff*acc[l*GN+k]+dt*V(v,0);
     acc[v*GN+k]=coeff*acc[v*GN+k]-.5*dt*(dx*sx*a+dy*sy*b+dz*sz*c);
   }
   return;
 }
''')
    if graded:
        # The frontier lies beyond causal support. This condition is only
        # valid for certified compact data; do not project out static fields.
        body[-1]='''
 if(x==0||x==NX-1||y==0||y==NY-1){
   for(int l=0;l<20;l++) acc[l*GN+k]=0.;
   return;
 }
'''
        if indexed:
            # A separate patch may drive these Dirichlet values at each
            # outer stage. acc holds the start data on these rows only.
            body[-1]='''
 if(x==0||x==NX-1||y==0||y==NY-1){
   if(mode==2) for(int l=0;l<10;l++){
     const int i=l*GN+k, j=i+10*GN;
     const double g0=acc[i], v0=acc[j], g1=u[i], v1=u[j];
     const bool fixed=(g0==g1 && v0==v1);
     acc[i]=fixed ? g1 : .5*(g0+g1)+.125*dt*(v0-v1);
     acc[j]=fixed ? v1 : 1.5*(g1-g0)/dt-.25*(v0+v1);
     if(!(isfinite(acc[i]) && isfinite(acc[j]))) atomicCAS(fail,0,9);
   }
   return;
 }
'''
    if cartesian:
        del body[vacuum_start:]
        for i,j in pairs:t[i,j]=var(f'T{i}{j}','0.')
    def first(a,l,offset='0'):
        _,p,m,h=directions[a-1]
        v=lambda j:f'V({l},({j})+({offset}))'
        if a==3:return f'(.5*{h}*({v(p)}-{v(m)}))'
        return f'(ap{a}*({v(p)}-{v(0)})+am{a}*({v(0)}-{v(m)}))'
    var('halftrace','0.5*'+S(P(at(B,i,j),at(t,i,j)) for i in I for j in I))
    for l,(i,j) in enumerate(pairs):
        temporal=f'V({10+l},0)'
        if moving:temporal=f'it*{temporal}+wt*.5*sz*(V({l},zp)-V({l},zm))'
        d[0,i,j]=var(f'd0{i}{j}',temporal)
        for a,p,m,dx in directions:
            value=first(a,l) if graded else f'.5*{dx}*(V({l},{p})-V({l},{m}))'
            if moving and a==3:value=f'iz*V({10+l},0)+wz*({value})'
            d[a,i,j]=var(f'd{a}{i}{j}',f'{value}+{bg(f"gr{a}{i}{j}")}')
    for a in I:
        for i,j in itertools.product(I,I):
            W[a,i,j]=var(f'w{a}{i}{j}',S(P(at(B,i,k),at(d,a,k,j)) for k in I))
        for i,j in pairs:
            L[a,i,j]=var(f'l{a}{i}{j}',f'.5*({at(d,i,a,j)}+{at(d,j,a,i)}-{at(d,a,i,j)})')
            db[a,i,j]=var(f'q{a}{i}{j}','-'+S(P(W[a,i,k],at(B,k,j)) for k in I))
    for k in I:
        for i,j in pairs:
            A[k,i,j]=var(f'a{k}{i}{j}',S(P(at(B,k,l),at(L,l,i,j)) for l in I))
    H,con,terms={},{},{}
    if dynamic:
        # F_i = mu f_i. Differentiate both factors at the RK stage.
        body.append('''#ifdef GH_BACKGROUND
 damping=GH_BACKGROUND+gwin*(damping-GH_BACKGROUND);
#endif''')
        # Use the normal and tangential decomposition in slicing.py.
        var('mu','gwin*gauge_rate')
        var('a2g','-1./b00')
        var('flapse','.25*(a2g+b00)')
        var('slapse','.5*(a2g-b00)')
        for i in I:
            # g00+alpha^2 = beta_i beta^i. The kernel's beta has inverse sign.
            var(f'tan{i}','-(g01*beta1+g02*beta2+g03*beta3)' if i==0 else f'g0{i}')
            var(f'fg{i}',('flapse' if i==0 else '0.')+f'-.5*tan{i}/alpha')
            var(f'F{i}',f'mu*fg{i}')
        for a,dm in enumerate(('gwin*gauge_slope','gwinx*gauge_rate','gwiny*gauge_rate','0.')):
            var(f'dln{a}',f'-.5*q{a}00/b00')
            for i in I:
                coeff=('2.*a2g-' if i==0 else '-')+f'tan{i}'
                lapse=f'slapse*dln{a}' if i==0 else '0.'
                var(f'dF{a}{i}',f'({dm})*fg{i}+mu*({lapse}-.5*(d{a}0{i}+({coeff})*dln{a})/alpha)')
    for k in I:
        H[k]=var(f'h{k}',S(P(at(B,a,b),bg(f'c0{k}{sym(a,b)}')) for a in I for b in I))
    for i in I:
        con[i]=var(f'con{i}',S(P(at(B,a,b),at(L,i,a,b)) for a in I for b in I)+'-'+S(P(at(G,i,k),H[k]) for k in I)
                   +(f'+F{i}' if dynamic else ''))
    if moving:
        var('nc','-alpha*'+S(f'(it*{at(B,0,k)}+iz*{at(B,3,k)})*con{k}' for k in I))
    else:var('nc','-alpha*'+S(P(at(B,0,k),con[k]) for k in I))
    if cartesian:body.append('monitor[p]=sqrt(con0*con0+con1*con1+con2*con2+con3*con3);')
    else:body.append('if(check) monitor[k]=sqrt(con0*con0+con1*con1+con2*con2+con3*con3);')
    if indexed:body.append('if(mode==3)return;')  # keep cached outer endpoint
    for a,i in itertools.product(I,I):
        r=[P(at(d,a,i,k),H[k]) for k in I]
        for j,k in itertools.product(I,I):
            if a in (1,2):
                r.extend(P(at(G,i,l),at(B,j,k),bg(f'c{a}{l}{sym(j,k)}')) for l in I)
            r.extend(P(at(G,i,l),at(db,a,j,k),bg(f'c0{l}{sym(j,k)}')) for l in I)
            r.append(P('(-1.)',at(db,a,j,k),at(L,i,j,k)))
        terms[a,i]=var(f'f{a}{i}',S(r))
    for l,(i,j) in enumerate(pairs):
        r=[P('(-1.)',at(L,k,i,j),H[k]) for k in I]
        for a,b in itertools.product(I,I):
            r.append(P('(-1.)',at(A,a,j,b),at(A,b,i,a)))
            r.append(P('.5',W[i,a,b],W[j,b,a]))
        r.append(f'.5*({terms[i,j]}+{terms[j,i]})')
        if dynamic:
            r.extend(f'{A[k,i,j]}*F{k}' for k in I)
            r.append(f'(-.5)*(dF{i}{j}+dF{j}{i})')
        # Add kappa (n_(i C_j) - g_ij n.C/2) to the reduced Ricci.
        if moving:
            normal=('it','0.','0.','iz')
            r.append(f'-.5*damping*({G[i,j]}*nc+alpha*({normal[i]}*con{j}+{normal[j]}*con{i}))')
        else:
            r.append(f'-.5*damping*({G[i,j]}*nc'+(f'+alpha*con{j}' if i==0 else '')+(f'+alpha*con{i}' if j==0 else '')+')')
        low=var(f'low{l}',S(r))
        dd=[]
        for a,p,m,dx in directions:
            if graded and a<3:
                dd.append(f'2.*b0{a}*{first(a,10+l)}')
                dd.append(f'b{a}{a}*(lp{a}*(V({l},{p})-V({l},0))+lm{a}*(V({l},{m})-V({l},0))+{bg(f"grr{a}{a}{i}{j}")})')
                for b in range(a+1,4):
                    v=first(b,l)
                    cross=f'ap{a}*({first(b,l,p)}-{v})+am{a}*({v}-{first(b,l,m)})'
                    dd.append(f'2.*b{a}{b}*({cross}+{bg(f"grr{a}{b}{i}{j}")})')
                continue
            dd.append(f'b0{a}*{dx}*(V({10+l},{p})-V({10+l},{m}))')
            dd.append(f'b{a}{a}*({dx}*{dx}*(V({l},{p})-2.*V({l},0)+V({l},{m}))+{bg(f"grr{a}{a}{i}{j}")})')
            for b,q,n,dy in directions:
                if b<=a: continue
                dd.append(f'2.*b{a}{b}*(.25*{dx}*{dy}*(V({l},{p}+({q}))-V({l},{p}+({n}))'
                          f'-V({l},{m}+({q}))+V({l},{m}+({n})))+{bg(f"grr{a}{b}{i}{j}")})')
        if moving:
            dd.append(f'(-ct)*V({10+l},0)-cw*.5*sz*(V({l},zp)-V({l},zm))')
        var(f'rhs{l}',f'(2.*({low}-T{i}{j}+halftrace*g{i}{j}-{bg(f"e{i}{j}")})-{S(dd)})/b00')
    if indexed:
        # Outer midpoint using both final Williamson residuals and
        # the end acceleration. See subcycle.py.
        body.append('if(mode==2){')
        for l in range(10):
            body.append(f'''{{
 const int i={l}*GN+k,j=i+10*GN;
 const double gm=u[i]-.5*dt*u[j]+(16./255.)*(acc[i]-(15./32.)*dt*u[j])+(24./85.)*dt*acc[j];
 const double vm=.5*u[j]+matter[i]-.125*dt*rhs{l};
 if(!(isfinite(gm) && isfinite(vm))) atomicCAS(fail,0,9);
 acc[i]=gm; acc[j]=vm;
}}''')
        body.append('} else {')
    for l in range(20):
        rhs=f'V({10+l},0)' if l<10 else f'rhs{l-10}'
        pos=f'{l}*count+p' if cartesian else f'{l}*GN+k'
        body.append(f'acc[{pos}]=coeff*acc[{pos}]+dt*({rhs});')
    if indexed:body.append('}')
    body.append(_shift_update(graded,indexed,cartesian,normal_halo))
    return '\n'.join(body+['#undef V','}'])
