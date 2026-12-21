"""Single wrong-sign scalar plus three material labels. h=1 and c=1.

Check the exact background and the principal part, including the two types
of free face. The counterexample with a common surface is a different law.
For gravity and the two independently moving surfaces use portal_slab.py.
"""
import numpy as np
import sympy as sp
from scipy.optimize import brentq
from portal_incremental import L,D,DENSITY,MU,body,star
from portal_slab import ONE_SCALAR,scalar,outgoing_branch


def background():
    d,mu=sp.Integer(int(DENSITY)),sp.Integer(int(MU))
    assert mu==d/4 and ONE_SCALAR.la==0 and ONE_SCALAR.cf==1
    c,z,b,r=sp.symbols('C z b r',positive=True)
    ps,py,pw=-c*c*z/(b*r),c*z/r,c/b
    rho=-ps-py-pw
    W=sp.diag(rho+ps,rho+py,rho+pw)
    B=sp.Matrix(3,3,sp.symbols('b:9'))
    one=dict(zip(list(B),list(sp.eye(3))))
    u=(W*B).trace()/2+d*sp.sqrt(B.det())+d*((B-sp.eye(3))**2).trace()/16
    hess=2*B.applyfunc(lambda v:u.diff(v).subs(one))
    u0=u.subs(one)
    assert sp.simplify(u0-d-rho)==0
    assert sp.simplify(hess-u0*sp.eye(3)-sp.diag(ps,py,pw))==sp.zeros(3)
    assert sp.simplify(hess-(W+d*sp.eye(3)))==sp.zeros(3)
    # R_ii give the energy flux coefficients. Static R^t_t=0.
    assert sp.simplify(W[2,2]-c*z*(c-b)/(b*r))==0
    assert 1/(L-1)+1/D<1.781<mu
    assert 2*mu<d
    assert np.isclose(star,np.arccos(np.pi/4))
    for n in (48,96,192):
        a=body(n,model='local')
        inertia=a.mass.diagonal().reshape(a.vol.shape)/(2*a.vol)
        assert np.max(np.abs(inertia[np.abs(abs(a.x[:,0])-star)<1.e-14]-DENSITY))<1.e-12
    # Infinite homogeneous reference, squared frequency polynomial in k^2.
    x=sp.Symbol('x')
    mat=sp.Matrix([[x/2-6,18],[-36,x+48]])
    for k2 in (0.,4.,100.):
        np.testing.assert_allclose(scalar(k2,ONE_SCALAR),np.array(mat.subs(x,k2),float))
    for p in (mat.det(),mat.trace(),mat.trace()**2-4*mat.det()):
        assert all(v>0 for v in sp.Poly(p,x).all_coeffs())
    print('Static density, stresses, principal speeds, W_phi zeros and bulk spectrum passed.')


def free_face():
    # theta face: P_phi=J, P_s=P_theta=0. N_ij=d_j xi_i.
    N=sp.Matrix(3,3,sp.symbols('n:9'))
    J=sp.Symbol('J',positive=True)
    W=sp.diag(-J,-J,0)
    def sq(a):
        return (a.T*a).trace()
    K=N[:2,:2]
    dev=(K+K.T-sp.eye(2)*K.trace())/2
    h=-J*(N.trace()**2-(N**2).trace())-2*N.trace()*(W*N).trace()
    h+=(W*(2*N**2+N*N.T)).trace()
    assert sp.expand(h+J*(2*sq(dev)+sq(N[:2,2])))==0
    # Tangential Fourier scale k=1. Normal displacement g, longitudinal i*u.
    # 4||sym N||^2-||N||^2 = squares - d_n[3/2 |g-u|^2].
    g,u,dg,du=sp.symbols('g u dg du',real=True)
    lhs=4*(dg**2+u**2+(du+g)**2/2)-(g**2+u**2+dg**2+du**2)
    rhs=3*(dg+(g-u)/2)**2+(du+(g+3*u)/2)**2-3*(g-u)*(dg-du)
    assert sp.expand(lhs-rhs)==0
    margin=2*MU-6/(L-1)
    assert margin>1.48
    print('Free solid face, lower bound relative to symmetric strain:',margin)


def locked_face():
    # Lock the two normal displacements with no surface stress or mass.
    # Decaying longitudinal and shear potentials in x<0, exp(u*t+i*y).
    def mismatch(u):
        t=u*u
        ql,qt,q0=np.sqrt([1+2*t,1+4*t,1+t])
        return ((t+.5)**2-.25*ql*qt)/(t*ql)-t/q0
    u=brentq(mismatch,.1,2.,xtol=1.e-14)
    ql,qt,q0=np.sqrt([1+2*u*u,1+4*u*u,1+u*u])
    # xi=(d_x Phi+i Psi, i Phi-d_x Psi); scalar T=t+pi.
    shear=2j*ql/(1+qt*qt)
    normal=ql+1j*shear
    pi=-u*normal/q0
    res=[2j*ql-(1+qt*qt)*shear,u*normal+q0*pi,
         2*MU*(ql**2+1j*qt*shear)+DENSITY*u*pi]
    assert abs(normal)>.1 and max(abs(np.array(res)))<1.e-10
    print('Common-surface growth rate divided by c*|k|:',u)


def plot():
    from pathlib import Path
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm,LinearSegmentedColormap
    from matplotlib.font_manager import FontProperties
    from matplotlib.ticker import FixedLocator
    folder=Path(__file__).parent
    ft=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
    bold=FontProperties(fname='C:/Windows/Fonts/msyhbd.ttc')
    fg='#142a43'
    plt.rcParams.update({'text.color':fg,'axes.labelcolor':fg,'xtick.color':fg,
                         'ytick.color':fg,'axes.edgecolor':'#d6e0e6','font.size':11})
    fig=plt.figure(figsize=(13.8,6.1),dpi=125,facecolor='white')
    fig.text(.048,.907,'弹性门框加一个负能标量',fontproperties=bold,fontsize=22)
    fig.text(.049,.843,'两项检验使用同一套材料参数。左图保留传送门，右图把材料放在平直背景中，仍允许引力波传播。',fontproperties=ft,fontsize=11.5)
    left=fig.add_axes([.074,.215,.346,.505])
    right=fig.add_axes([.603,.215,.35,.505])
    colors=LinearSegmentedColormap.from_list('amplitude',['#0c1829','#173967','#158595','#addeae','#f7da71','#eb732c','#bc1730'])
    mm=.18/np.pi*1e3
    ns=.18/np.pi/299792458*1e9
    with np.load(folder/'incremental_profiles.npz') as data:
        assert data['n']==192
        x,t,v=data['local_x']*mm,data['local_tau']*ns,abs(data['local_v'])
    im=left.pcolormesh(x,t,v/v.max(),cmap=colors,norm=LogNorm(vmin=.001,vmax=1.),shading='nearest')
    left.set_facecolor('#0c1829')
    for u in (-star*mm,star*mm):
        left.axvline(u,color='white',ls=(0,(3,3)),alpha=.94,lw=1.3)
    left.set(xlim=(-90,90),ylim=(0,5*ns),xticks=[-90,-60,-30,0,30,60,90])
    left.set_title('门框扭转波穿过两条零惯性线',loc='left',fontproperties=bold,fontsize=14,pad=14)
    left.set_xlabel('穿门方向的位置 s（mm）',fontproperties=ft,fontsize=11.5,labelpad=5)
    left.set_ylabel('时间（ns）',fontproperties=ft,fontsize=11.5)
    box=fig.add_axes([.434,.215,.012,.505])
    bar=fig.colorbar(im,cax=box)
    bar.ax.yaxis.set_major_locator(FixedLocator([.001,.01,.1,1.]))
    bar.ax.set_yticklabels(['0.1%','1%','10%','100%'])
    bar.ax.set_title('角速度幅值',fontproperties=ft,fontsize=10.5,pad=14)
    vals=outgoing_branch(verbose=False)
    eta,growth=vals[:,0],vals[:,2]*1e3/ns
    right.spines['top'].set_visible(False)
    right.spines['right'].set_visible(False)
    right.set_axisbelow(True)
    right.grid(axis='y',color='#dce5eb')
    right.plot(eta,growth,lw=2.6,c='#127c83',marker='o',markersize=7,markeredgecolor='white')
    right.scatter([1],[growth[-1]],s=83,c='#bf3326',edgecolor='white',zorder=4)
    right.set(xlim=(-.025,1.025),ylim=(-.025,.9),xticks=[0,.25,.5,.75,1],yticks=[0,.2,.4,.6,.8])
    right.set_title('无门平板的一个振动模随辐射增强而增长',loc='left',fontproperties=bold,fontsize=14,pad=14)
    right.set_xlabel('外部条件参数 η',fontproperties=ft,fontsize=11.5,labelpad=5)
    right.set_ylabel('振幅增长率（每微秒）',fontproperties=ft,fontsize=11.5)
    right.text(.014,.17,'驻波',fontproperties=ft,fontsize=10.5)
    right.text(.975,.50,f'纯出射时约 {1/growth[-1]:.2f} 微秒\n振幅增至原来的 e 倍',ha='right',va='top',fontproperties=ft,fontsize=11.5,color='#a02a1f')
    for ax in (left,right):
        ax.tick_params(length=0,pad=6)
    fig.text(.049,.052,'白线位于 ±38.24 mm。颜色表示截面中心线上的相对角速度绝对值，按峰值归一。',fontproperties=ft,fontsize=10)
    fig.text(.573,.052,'η 从 0 到 1 对应驻波到纯出射。这里的增长时间只适用于平板。',fontproperties=ft,fontsize=10)
    fig.savefig(folder.parent/'单负能标量_过零与辐射对照.png')
    plt.close(fig)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--plot',action='store_true')
    args=parser.parse_args()
    background()
    free_face()
    locked_face()
    if args.plot:
        plot()
