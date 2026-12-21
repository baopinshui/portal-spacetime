"""Generate or plot the same-gravitational-data comparison. By default use existing CSV."""
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import ticker
from matplotlib.font_manager import FontProperties
from portal_axial_energy import run

path=Path(__file__).with_suffix('.csv')
opt=argparse.ArgumentParser()
opt.add_argument('--compute',action='store_true')
if opt.parse_args().compute:
    a=np.array([run(n=96,lam=lam,seed='electric',samples=6) for lam in (None,2.,-2.)])
    assert np.max(abs(a[:,:,6:]))<1e-9
    header='ct_h,'+','.join(model+'_'+observable for model in ('free','positive','negative')
                             for observable in ('M','G','A','B'))
    np.savetxt(path,np.column_stack([a[0,:,0],*(part[:,1:5] for part in a)]),
               delimiter=',',header=header,comments='')

values=np.loadtxt(path,delimiter=',',skiprows=1)
t=values[:,0]*(.18/np.pi)*1e9/299792458
free,pos,neg=np.split(values[:,1:],3,axis=1)
np.testing.assert_allclose(values[0,1:],np.tile([0,1,0,0],3),atol=1.e-15)
assert np.max(abs(free[:,1]-1))<.002 and np.min(free[:,2:])>=0
assert np.max(abs(neg[:,0]+neg[:,1]-1))<.002 and np.min(neg)>=0
assert pos[-1,1]>1e3 and pos[-1,0]<-1e3
assert abs((pos[-1,1]+pos[-1,0]-1)/pos[-1,1])<.001
print('t(ns), G free, G +2, G -2, free A+B')
print(np.column_stack((t,free[:,1],pos[:,1],neg[:,1],free[:,2]+free[:,3]))[::6])

ink='#152C3C'
teal='#017767'
navy='#4B53AC'
red='#B83128'
muted='#496277'
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
bold=FontProperties(fname='C:/Windows/Fonts/msyhbd.ttc')
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':'#CCD5DD',
                     'xtick.color':muted,'ytick.color':muted,'font.size':11})
fig,(ax,bx)=plt.subplots(1,2,figsize=(12,5.8),dpi=130)
fig.subplots_adjust(left=.07,right=.975,bottom=.21,top=.72,wspace=.25)
fig.text(.045,.90,'同一个引力扰动，三种门框响应',fontproperties=bold,fontsize=22)
fig.text(.045,.83,'半径 2 m    /    半厚度 9 cm    /    轴对称线性扭转    /    初始引力扰动能归一为 1',fontproperties=font,fontsize=11,color=muted)
for a in (ax,bx):
    a.set_xlim(0,1.16)
    a.set_xticks(np.arange(0,1.1,.2))
    a.set_xlabel('时间（ns）',fontproperties=font,fontsize=11)
    a.tick_params(length=0,pad=7)
    a.spines[['right','top','left']].set_visible(False)
    a.grid(axis='y',color='#DFE6EA',lw=.8)
    a.set_axisbelow(True)
ax.set_yscale('log')
ax.set_ylim(.47,3400)
ax.set_yticks([1,10,100,1000],['1','10','100','1,000'])
ax.yaxis.set_minor_locator(ticker.NullLocator())
ax.set_title('全域引力扰动能（对数刻度）',loc='left',fontproperties=bold,fontsize=13,pad=14)
for part,col,ls,label in [(pos,red,'-','四标量 +2'),(free,teal,'-','自由滑动'),(neg,navy,'--','四标量 −2')]:
    ax.plot(t,part[:,1],color=col,ls=ls,lw=2.2,label=label)
ax.legend(prop=font,loc='upper left',frameon=False,handlelength=2.1)
ax.text(.88,1620,f'{pos[-1,1]:,.0f} 倍',color=red,fontproperties=bold,fontsize=12)
bx.set_title('自由滑动时，波能传到了哪里',loc='left',fontproperties=bold,fontsize=13,pad=14)
bx.set_ylim(0,1.02)
bx.yaxis.set_major_formatter(ticker.PercentFormatter(xmax=1,decimals=0))
for arr,color,lbl,off in [(free[:,2]+free[:,3],ink,'两端合计',.014),
                          (free[:,3],teal,'B 端',.036),(free[:,2],navy,'A 端',-.074)]:
    bx.plot(t,arr,color=color,lw=2.2)
    bx.text(.801,arr[-1]+off,f'{lbl}  {arr[-1]:.1%}',color=color,fontproperties=bold,fontsize=10.5)
fig.text(.045,.038,'右图按初始能量计，统计两端真空区内的场能，包含近场。各条曲线均从同一份初始外曲率出发。',fontproperties=font,fontsize=10,color=muted)
fig.savefig(path.parent.parent/'门框响应_同一引力扰动.png')
