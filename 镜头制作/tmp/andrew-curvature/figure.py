from pathlib import Path
import json

import numpy as np
from PIL import Image
from matplotlib import pyplot as plt
from matplotlib import colors, font_manager
from matplotlib.colors import LinearSegmentedColormap

work = Path(__file__).resolve().parent
root = work.parents[1]
original = next((root/'剪辑/视频/andrewglez').glob('d36f*.png'))
rgb = np.asarray(Image.open(original).convert('RGB'),dtype=float)
bar_rows = np.arange(300,907)
bar = np.median(rgb[bar_rows,827:840],axis=1)
rho = np.empty((31,31))
for j in range(31):
    for i in range(31):
        x=round(499.5+(i-15)*18.44)
        y=round(602.5-(j-15)*18.44)
        sample=np.median(rgb[y-6:y+7,x-6:x+7],axis=(0,1))
        error=np.sum((bar-sample)**2,axis=1)
        matched=np.median(bar_rows[error==error.min()])
        rho[j,i]=(757.3-matched)/1051.5
assert -.15<rho.min()<-.13 and .42<rho.max()<.45
(work/'density.json').write_text(json.dumps(np.round(rho,3).tolist(),separators=(',',':')),'utf8')

def curvature(q,v,acc):
    u=np.clip((q-.2)/.8,0,1)
    f=1-u**3*(10+u*(-15+6*u))
    fp=-30*u**2*(1-u)**2/.8
    fpp=-60*u*(1-u)*(1-2*u)/.8**2
    d=1-v*v*f*(1-f)
    return (2*acc*fp-v*v*d*fpp-.5*v**4*(1-2*f)*fp**2)/d**2

font_manager.fontManager.addfont('C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],
                     'axes.unicode_minus':False,'font.size':11,'mathtext.fontset':'stix'})
palette=LinearSegmentedColormap.from_list('energy',[
    (0,'#246088'),(.49,'#e4edf2'),(.5,'#f5f5f1'),(.51,'#f5ede6'),(1,'#ac371b')])
fig=plt.figure(figsize=(12,5.8),layout='constrained',facecolor='white')
g=fig.add_gridspec(1,2,width_ratios=[.94,1.1],wspace=.15)
left=fig.add_subplot(g[0]);right=fig.add_subplot(g[1])
im=left.imshow(rho,extent=(-.8,.8,-.8,.8),origin='lower',interpolation='nearest',
    cmap=palette,norm=colors.TwoSlopeNorm(vmin=-.15,vcenter=0,vmax=.45))
left.set(xlim=(-.49,.49),ylim=(-.49,.49),xlabel='$z$',ylabel='$y$')
left.set_title('门面上的能量密度',loc='left',fontsize=16,pad=23)
left.text(0,1.012,'作者截图读数  ·  t = −0.5，x = l(t)',transform=left.transAxes,fontsize=10,color='#49606b')
cb=fig.colorbar(im,ax=left,orientation='horizontal',fraction=.082,pad=.055,
                ticks=[-.15,-.10,0,.15,.30,.45],aspect=35)
cb.set_label(r'$\rho$  （原图单位 $G^{-1}$）')
q=np.linspace(0,1.35,601)
r=curvature(q,.6,.3)
right.axvspan(.2,1,color='#eaf0f1')
right.axhline(0,color='#69767c',lw=1)
right.plot(q,r,color='#11655c',lw=2.7)
right.fill_between(q,0,r,color='#11655c',alpha=.11)
right.text(.60,.965,'插值区',ha='center',va='top',transform=right.get_xaxis_transform(),color='#42585e')
right.set_title('沿穿门方向的时空标量曲率',loc='left',fontsize=16,pad=23)
right.text(0,1.012,'按 PDF 第 1 页计算  ·  示例 v/c = 0.60，aδ/c² = 0.30',transform=right.transAxes,fontsize=10,color='#49606b')
right.set(xlim=(0,1.35),xlabel=r'距运动门面的距离  $X/\delta$',ylabel=r'$R_{(2)}\,\delta^2$')
right.set_box_aspect(.79)
for a in (left,right):
    a.spines[['top','right']].set_visible(False)
    a.tick_params(color='#b0b6b5')
    a.spines[['left','bottom']].set_color('#9aa5a5')
fig.suptitle('andrewglez 加速门',fontsize=21,x=.035,ha='left')
out=root/'剪辑/分镜/andrewglez_能量密度与曲率.png'
fig.savefig(out,dpi=160,bbox_inches='tight',pad_inches=.25)
print(out,'range',rho.min(),rho.max(),r.min(),r.max())
