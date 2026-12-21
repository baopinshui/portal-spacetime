from model import *
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib import patheffects as effects
from matplotlib.ticker import FuncFormatter
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
from scipy.optimize import brentq
import math

work=Path(__file__).resolve().parent
cn=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
bold=FontProperties(fname='C:/Windows/Fonts/msyhbd.ttc')
ink='#142f40'; muted='#465f70'; grid='#dee7eb'
teal='#007974'; blue='#1b608d'; orange='#cc531a'; red='#b11f4d'
aqua='#86a6b2'; sky='#487b95'; ghost='#a5b9c2'; bg='#ffffff'
mpl.rcParams.update({'font.size':11.5,'axes.labelcolor':ink,'text.color':ink,'xtick.color':muted,'ytick.color':muted,
                     'axes.unicode_minus':True,'pdf.fonttype':42,'savefig.facecolor':bg,'figure.facecolor':bg})
halo=[effects.withStroke(linewidth=4,foreground='white')]
def figtext(fig,x,y,text,size=12,color=ink,b=False,align='left'):
    fig.text(x,y,text,fontproperties=bold if b else cn,fontsize=size,color=color,ha=align,va='center')
def lab(ax,x,y,text,size=11,col=ink,b=False,ha='center',va='center',back=True):
    a=ax.text(x,y,text,fontproperties=bold if b else cn,fontsize=size,color=col,ha=ha,va=va,zorder=30,clip_on=False)
    if back:a.set_path_effects(halo)
    return a
def base(ax,low,high,ticks,main=False):
    ax.set_xlim(0,8);ax.set_ylim(low,high)
    ax.set_axisbelow(True)
    ax.set_xticks([0,2,4,6,8])
    ax.set_yticks(ticks)
    ax.tick_params(length=0,pad=7,labelsize=11.5)
    for s in ('top','right','left','bottom'):ax.spines[s].set_visible(False)
    ax.set_xticklabels(['0','2','4','6','8'])
    ax.grid(axis='both',color=grid,lw=.75)
    ax.axvline(0,lw=2.4,c='#c6812b',clip_on=False,zorder=2)
    ax.axvline(8,lw=2.4,c='#2175aa',clip_on=False,zorder=2)
    if main:ax.axhline(0,lw=1,c='#a3b6bf')
    else:ax.axhline(low,lw=.8,c=grid)
def mark(ax,x,y,c,ms=6,fill=None):
    ax.plot([x],[y],marker='o',ms=ms,mec=c,mfc=fill or c,mew=1.6,clip_on=False,zorder=26)
def arrow(ax,fn,x,dx,col):
    ax.annotate('',xy=(x-dx,fn(x-dx)),xytext=(x,fn(x)),arrowprops=dict(arrowstyle='-|>',color=col,lw=1.8,mutation_scale=16,shrinkA=0,shrinkB=0),zorder=11)
def top(ax,d):
    base(ax,0,6.08,range(7),True)
    z=np.linspace(0,H,1401)
    for n in reversed(range(9)):
        tt=np.linspace(d.T[n],d.t(n,0.),1201)
        col=[teal,blue,'#3f7193','#5a839c','#678aa3','#8ca5b4','#8ca5b4','#a3b1bd','#a3b1bd'][n]
        ax.plot(d.z(n,tt),tt,color=col,lw=2.6 if n==0 else 2.1 if n==1 else 1.4,zorder=6-n*.35)
    ax.plot(z,t_light(z),color=red,dashes=[5,3],lw=2.2,zorder=8)
    start=d.h
    arrow(ax,lambda s:d.t(0,s),start*.63,.23,teal)
    arrow(ax,lambda s:d.t(1,s),4.84,.31,blue)
    arrow(ax,lambda s:d.t(2,s),3.30,.28,sky)
    mark(ax,start,0,teal,7)
    if start<8:lab(ax,start-.19,.27,'静止释放',11.4,teal,True,'right')
    mark(ax,0,d.t(0,0.),teal,6.3,'white')
    mark(ax,8,d.T[1],blue,6.3,'white')
    lab(ax,.20,d.t(0,0.)+.19,'入门 %.3f s'%d.t(0,0.),10.6,teal,False,'left')
    lab(ax,7.81,d.T[1]-.22,'出门 %.3f s'%d.T[1],10.6,blue,False,'right')
    lab(ax,start*.49,d.t(0,start*.49)-.46,'第 0 轮',11.2,teal,True)
    lab(ax,3.75,d.t(1,3.75)-.34,'第 1 轮',11.2,blue,True)
    lab(ax,7.8,5.65,'出门时刻的极限',10.8,red,False,'right')
    lab(ax,7.8,5.21,'4.337996 s',12.5,red,True,'right')
    ax.annotate('',xy=(8,t_star+.012),xytext=(7.45,5.015),
        arrowprops=dict(arrowstyle='-',color=red,lw=1.0,shrinkA=0,shrinkB=2),zorder=13)
    mark(ax,8,t_star,red,4.5)
    lab(ax,.16,.27,'下门',10.5,'#a7691b',True,'left')
    lab(ax,7.84,.27,'上门' if start<8 else '上门静止释放',10.5,blue if start<8 else teal,True,'right')
def detail(ax,d):
    base(ax,-6.3,6.6,[-6,-4,-2,0,2,4,6])
    z=np.linspace(0,H,1601)
    for n in range(27,7,-1):
        y=d.residual(n,z)
        col=ghost if n>=16 else aqua
        w=1.05
        if n in [8,9,12,15]:
            col=teal if n%2==0 else sky;w=1.75
        if n in [10,11]:
            col=blue if n==10 else orange;w=1.95
        ax.plot(z,y,c=col,lw=w,zorder=3 if n not in (10,11) else 5)
    ax.axhline(0,lw=1.9,color=red,dashes=[5,3],zorder=10)
    if d is A:
        zx,tx,yx=d.cross(10,11)
        mark(ax,zx,yx,ink,6,'white')
        ax.annotate('',xy=(zx,yx),xytext=(3.18,6.13),arrowprops=dict(arrowstyle='-',color=ink,shrinkA=1,shrinkB=5,lw=1.1),zorder=24)
        lab(ax,3.21,6.12,'第 10、11 轮自交',11.1,ink,True,'left')
        lab(ax,7.7,d.residual(8,7.7)+.95,'第 8 轮',10.4,teal,True,'right')
        x0=brentq(lambda p:d.residual(8,p),0,8)
        mark(ax,x0,0,teal,5,'white')
        ax.annotate('',xy=(x0,0),xytext=(1.20,-2.05),arrowprops=dict(arrowstyle='-',color=teal,lw=1,shrinkB=5),zorder=20)
        lab(ax,.38,-2.59,'第 8 轮穿过闭合光线',10.9,teal,True,'left')
    else:
        for n in [12,13,14,15]:
            x=[5.3,3.85,2.4,1.1][n-12]
            lab(ax,x,d.residual(n,x),f' {n} ',10.1,teal if n%2==0 else sky,True)
        lab(ax,4.02,3.76,'所有轮次都早于闭合光线到达',12.2,ink,True)
        lab(ax,4.02,2.14,'图中可见第 12 轮及之后的轨迹',10.8,muted)
    ax.set_xlabel('高度 z（m）',fontproperties=cn,fontsize=12,labelpad=9)
def comparison():
    fig=plt.figure(figsize=(13.4,10.6))
    pos=[.089,.572];wd=.387
    for i,d in enumerate([A,F]):
        x=pos[i]
        figtext(fig,x+.5*wd,.962,('从 8 m 高处释放','从 4 m 高处释放')[i],17,ink,True,'center')
        t=fig.add_axes([x,.558,wd,.359])
        top(t,d)
        if not i:t.set_ylabel('地面系时间 t（s）',fontproperties=cn,fontsize=12.5,labelpad=13)
        t.set_xlabel('高度 z（m）',fontproperties=cn,fontsize=12,labelpad=8)
        q=fig.add_axes([x,.104,wd,.273])
        detail(q,d)
        if not i:q.set_ylabel('相对闭合光线的时间差（ms）',fontproperties=cn,fontsize=12.4,labelpad=10)
    figtext(fig,.089,.431,'局部放大',14,ink,True)
    figtext(fig,.186,.431,'每个高度都减去闭合光线经过该处的时刻，交点保持不变。',11.7,muted)
    fig.add_artist(Line2D([.779,.821],[.431]*2,c=red,dashes=[5,3],lw=2,transform=fig.transFigure))
    figtext(fig,.831,.431,'闭合光线',11.7,red,True)
    figtext(fig,.089,.018,'下门 z = 0 m，上门 z = 8 m。每轮从右向左下落，穿门后从右侧接续。',10.6,muted)
    figtext(fig,.958,.018,'c = 5 m/s     g = 1 m/s²     零厚门，自由质点',10.6,muted,False,'right')
    return fig
def gap():
    fig=plt.figure(figsize=(12.8,5.25))
    figtext(fig,.093,.925,'第 11 轮与第 10 轮经过同一高度的时间差',17,ink,True)
    figtext(fig,.093,.836,'正值表示第 11 轮更晚到达，负值表示它已经超过第 10 轮。沿下落方向从右向左读。',11.9,muted)
    ax=fig.add_axes([.094,.176,.833,.59])
    base(ax,-1.1,6.34,[-1,0,1,2,3,4,5,6])
    ax.axhline(0,color=ink,lw=1.2,ls=(0,(5,4)))
    z=np.linspace(0,8,801)
    for d,col in [(F,blue),(A,orange)]:
        fn=lambda p:1000*(d.t(11,p)-d.t(10,p))
        ax.plot(z,fn(z),c=col,lw=2.7,zorder=5)
        for x,delta,ha in [(0,.11,'left'),(8,-.11,'right')]:
            mark(ax,x,fn(x),col,6)
            lab(ax,x+delta,fn(x)+(-.59 if x==0 else .49),f'{fn(x):+.3f} ms'.replace('-','−'),11.4,col,True,ha)
        lab(ax,4.45,fn(4.45)+.52,'%d m 释放'%d.h,12,col,True)
        arrow(ax,fn,6.1,.32,col)
    x,t,_=A.cross(10,11)
    mark(ax,x,0,orange,8,'white')
    ax.annotate('',xy=(x,0),xytext=(x,1.72),arrowprops=dict(arrowstyle='-',lw=1.2,color=orange,shrinkB=6))
    lab(ax,x,2.47,'两轮同时到达',12,orange,True)
    lab(ax,x,1.96,f'z = {x:.4f} m     t = {t:.6f} s',11.3,ink)
    ax.set_ylabel('到达时间差（ms）',fontproperties=cn,fontsize=12,labelpad=14)
    ax.set_xlabel('高度 z（m）',fontproperties=cn,fontsize=12,labelpad=8)
    return fig

if __name__=='__main__':
    figs=[comparison(),gap()]
    with PdfPages(work/'地面系时空图_8m与4m.pdf') as out:
        for fig,file in zip(figs,['overview','difference']):
            fig.savefig(work/(file+'.png'),dpi=100)
            fig.savefig(work/(file+'-hd.png'),dpi=190)
            out.savefig(fig)

