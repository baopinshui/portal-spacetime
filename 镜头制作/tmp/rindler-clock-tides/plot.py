from check import *
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager as fm
from matplotlib.ticker import FuncFormatter

font=fm.FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
bold=fm.FontProperties(fname='C:/Windows/Fonts/msyhbd.ttc')
dark='#1c3345';muted='#526a76';blue='#007887';red='#b44224';grid='#d8e1e3'
plt.rcParams.update({'font.size':12,'text.color':dark,'xtick.color':muted,'ytick.color':muted,'axes.unicode_minus':True,'axes.axisbelow':True})
s,k,z=integrate(1.,5.,8.,.30,3.)
fig=plt.figure(figsize=(10.4,7.35),facecolor='#ffffff')
def text(x,y,t,fs=12,col=dark,b=False,ha='left'):
    fig.text(x,y,t,fontsize=fs,fontproperties=bold if b else font,color=col,ha=ha,va='center')
text(.07,.941,'穿过门面时，两个自由落体质点怎样靠近？',20,b=True)
text(.07,.884,'低光速示例     c = 5 m/s     g = 1 m/s²     门心间距 8 m     通道厚 60 cm     入射速率 3 m/s',11,muted)
s=s*100;sep=30/np.sqrt(3)
def axes(y,h,yl,yt):
    ax=fig.add_axes([.107,y,.823,h])
    ax.set_xlim(-30,30);ax.set_ylim(*yl)
    ax.set_xticks([-30,-sep,0,sep,30])
    ax.set_yticks(yt)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=7,labelsize=10)
    ax.grid(axis='y',color=grid,lw=.6)
    ax.axhline(0,color='#738996',lw=1)
    for v in [-sep,sep]:ax.axvline(v,color='#94a7ad',lw=1,ls=(0,(3,3)))
    return ax
text(.07,.807,'沿运动方向的潮汐加速度 ÷ 当地间距',13,b=True)
text(.93,.807,'单位  1/s²',11,muted,ha='right')
ax=axes(.51,.249,(-1.68,.85),[-1.5,-1,-.5,0,.5])
ax.set_xticklabels([])
for c,sign in [(blue,1),(red,-1)]:
    ax.fill_between(s,k,0,where=k*sign>=0,color=c,alpha=.105,interpolate=True)
    ax.plot(s,np.where(k*sign>=-0.003,k,np.nan),color=c,lw=2.6)
for v,txt,c in [(-24,'拉伸',blue),(0,'挤压',red),(24,'拉伸',blue)]:
    ax.text(v,0.7 if v else -.55,txt,color=c,fontproperties=bold,fontsize=12,ha='center',va='center')
ax.text(0,-1.17,'−1.515',fontsize=12,ha='center',color=red)
text(.07,.455,'初始相隔 1 cm 时，间距相对入门时的变化',13,b=True)
text(.93,.455,'单位  μm',11,muted,ha='right')
ax=axes(.172,.235,(-54,8),[-50,-40,-30,-20,-10,0])
ax.set_xticklabels(['−30','−17.32','0','+17.32','+30'])
dl=z[1]*1e4
ax.plot(s,dl,color=dark,lw=2.4)
ax.scatter([30],[dl[-1]],color=red,s=40,zorder=4,clip_on=False)
ax.text(28.7,-49.5,'−47.63 μm',ha='right',va='center',fontsize=11,color=red,bbox=dict(fc='white',ec='none',pad=1))
ax.annotate('出门前仍在靠近',xy=(25,dl[1100]),xytext=(20,-16),ha='center',color=muted,fontsize=11,fontproperties=font,arrowprops=dict(arrowstyle='-',color=muted,linewidth=1.1))
text(.107,.104,'下门入口',11,b=True)
text(.518,.104,'通道坐标 s（cm）',11,muted,ha='center')
text(.93,.104,'上门出口',11,b=True,ha='right')
text(.07,.042,'两质点起初相对静止。间距在随落标架中按一阶测地偏离计算，忽略材料内力。',10,muted)
fig.savefig(here/'门内潮汐与间距.png',dpi=160)
fig.savefig(here/'proof.png',dpi=97)

