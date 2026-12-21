"""Regression tests and optional time-distance diagram for the two candidate laws."""
from pathlib import Path
import argparse
import numpy as np
import sympy as S
from scipy.sparse.linalg import splu
from portal_incremental import (body, solve, initial_packet, star, MU, LAME, DENSITY,
                                SOUND, grad, div_adj, spectrum)

def verify():
    # The completion of the square uses F' = cos x (2 cos x - pi/2).
    x,y,D0=S.symbols('x y D',real=True)
    c=S.cos(x)
    z=S.cos(y)
    b=S.pi/2-c
    p=1+b*z/D0
    F=x+S.sin(x)*(c-S.pi/2)
    assert S.trigsimp(F.diff(x)-c*(2*c-S.pi/2))==0
    assert F.subs(x,0)==F.subs(x,S.pi/2)==0
    V=2*z*F.diff(x)/(D0*p**2)
    h=2*z*F/(D0*p**2)
    A=2*c*b/p
    J=4*F*z*z*S.sin(x)/(D0**2*p**3)
    assert S.simplify((V-h.diff(x))-J)==0
    assert S.simplify(A*J-h**2-4*F*z*z*(2*c*b*S.sin(x)-F)/(D0**2*p**4))==0
    # Flat scalar check: no complex roots at any wave number for the selected f.
    d,mu,la=S.Integer(int(DENSITY)),S.Integer(int(MU)),S.Integer(int(LAME))
    f=S.Rational(str(SOUND))**2
    K=la+2*mu/3
    c2=(la+2*mu)/d
    A0,B0=(d+3*K)/2,d*(1+3*f)/2
    k=S.symbols('k2',positive=True)
    mat=S.Matrix([[c2*k+2*mu-A0,A0],[2*mu-B0,f*k+B0]])
    for poly in (mat.det(),mat.trace(),mat.trace()**2-4*mat.det()):
        assert all(v>0 for v in S.Poly(poly,k).all_coeffs())
    assert c2<f<1
    print('Square completion and flat bulk dispersion checked.')
    for n in (24,48,96):
        vals=spectrum(n)
        assert 8e-5<vals[0]<9e-5 and vals[1]>.9
        for model in ('local','gradient'):
            a=body(n,model=model)
            assert np.all(a.signed[(np.abs(abs(a.x[:,0])-star)<1e-14)]==0)
            psi=initial_packet(a.x,a.y,'core')
            qx,qy=grad(-psi,a.dx)
            load=div_adj(a.kx*qx,a.ky*qy,a.dx)
            acc=splu(a.mass).solve(load.ravel()).reshape(psi.shape)
            far=np.max(abs(acc[a.x[:,0]<-1]))
            assert far==0 if model=='local' else 3.9<far<4.1
        print('n',n,'gradient M eigenvalues near 0:',vals,'distant initial acceleration',far)
    # Compare physical diagnostics at fixed time, the two root placements and extra padding.
    for model in ('local','gradient'):
        t=solve(48,model=model)
        large=solve(48,extra=2.,model=model)
        np.testing.assert_allclose(t[:,:8],large[:,:8],rtol=1.e-10,atol=1.e-11)
        plain=solve(48,fit=False,model=model)
        assert abs(t[-1,3]-plain[-1,3])<.001
        assert np.max(abs(t[:,1:4].sum(axis=1)-1))<.003
        assert t[-1,6]>0 and t[-1,4:6].min()>0
        print('Extra padding and shifted mesh passed for',model)


def compute(n,folder):
    saved={}
    for model in ('local','gradient'):
        trace={}
        table=solve(n=n,duration=5,model=model,trace=trace)
        for key in ('v','x','tau'):
            saved[model+'_'+key]=np.array(trace[key])
        print(model,n,'last',table[-1],flush=True)
        np.savetxt(folder/('incremental_'+model+'.csv'),table,delimiter=',',
                   header='ct_h,kinetic,strain,gravity,A,B,strain_outside_roots,v_star,drift,Gauss,curl,edge',comments='')
    np.savez_compressed(folder/'incremental_profiles.npz',**saved,n=n)


def draw(folder):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm,LinearSegmentedColormap
    from matplotlib.font_manager import FontProperties
    from matplotlib.ticker import FixedLocator
    data=np.load(folder/'incremental_profiles.npz')
    ft=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
    bold=FontProperties(fname='C:/Windows/Fonts/msyhbd.ttc')
    fg='#162938'
    plt.rcParams.update({'text.color':fg,'axes.labelcolor':fg,'xtick.color':fg,
                         'ytick.color':fg,'axes.edgecolor':'#DCE3ED','font.size':11})
    fig,axes=plt.subplots(1,2,figsize=(12.7,6),dpi=125)
    fig.subplots_adjust(left=.079,right=.887,bottom=.21,top=.755,wspace=.09)
    fig.text(.051,.905,'同一处扭转，环向速度如何越过零惯性截面',fontproperties=bold,fontsize=21)
    fig.text(.052,.841,'初始形变局限在中间区域，初速处处为零。白色虚线标出总环向惯性变号处，时间从下往上。',fontproperties=ft,fontsize=11)
    colors=LinearSegmentedColormap.from_list('amplitude',['#0c1829','#173967','#158595','#addeae','#f7da71','#eb732c','#bc1730'])
    mm=.18/np.pi*1e3
    ns=.18/np.pi/299792458*1e9
    top=max(abs(data[name+'_v']).max() for name in ('local','gradient'))
    for ax,name,label in zip(axes,('local','gradient'),['固体与流体独立运动','含速度梯度的材料']):
        x=data[name+'_x']*mm
        t=data[name+'_tau']*ns
        v=abs(data[name+'_v'])/top
        norm=LogNorm(vmin=.001,vmax=1.)
        ax.set_facecolor('#0c1829')
        im=ax.pcolormesh(x,t,v,cmap=colors,norm=norm,shading='nearest',rasterized=True)
        for u in (-star*mm,star*mm):
            ax.axvline(u,color='white',ls=(0,(3,3)),alpha=.93,lw=1.3)
        ax.set(xlim=(-90,90),ylim=(0,5*ns),xticks=[-90,-60,-30,0,30,60,90])
        ax.set_title(label,loc='left',fontproperties=bold,fontsize=14,pad=10)
        ax.set_xlabel('穿门方向的位置 s（mm）',fontproperties=ft,fontsize=11)
        ax.tick_params(length=0,pad=6)
    axes[0].set_ylabel('时间（ns）',fontproperties=ft,fontsize=11)
    axes[1].tick_params(labelleft=False)
    box=fig.add_axes([.91,.21,.013,.545])
    bar=fig.colorbar(im,cax=box)
    bar.ax.yaxis.set_major_locator(FixedLocator([.001,.01,.1,1.]))
    bar.ax.set_yticklabels(['0.1%','1%','10%','100%'])
    bar.ax.set_title('速度幅值',fontproperties=ft,fontsize=11,pad=13)
    fig.text(.052,.055,'取门框截面 θ = 0 处的相对角速度绝对值，按两图共同峰值归一。色标为对数，低于 0.1% 用最暗色显示。',fontproperties=ft,fontsize=10)
    fig.savefig(folder.parent/'增量本构_环向过零.png')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--compute',action='store_true')
    ap.add_argument('--plot',action='store_true')
    ap.add_argument('--n',type=int,default=96)
    args=ap.parse_args()
    folder=Path(__file__).parent
    if args.compute:
        compute(args.n,folder)
    if args.plot:
        draw(folder)
    if not args.compute and not args.plot:
        verify()
