"""Standalone numerical snapshot; does not render or automate a web browser."""
import json,pathlib,gzip,base64
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap,Normalize
from matplotlib import font_manager
HERE=pathlib.Path(__file__).resolve().parent
font=pathlib.Path('C:/Windows/Fonts/msyh.ttc')
if font.exists():font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams['axes.unicode_minus']=False
palette=LinearSegmentedColormap.from_list('preview',['#1b337d','#247fa6','#3dbbb2','#e3c65b','#ed6a35'])
fig,axs=plt.subplots(2,2,figsize=(12,9),layout='constrained',facecolor='#10161c')
yaw=.65;pitch=.4;right=np.array([np.cos(yaw),0,-np.sin(yaw)]);up=np.array([-np.sin(pitch)*np.sin(yaw),np.cos(pitch),-np.sin(pitch)*np.cos(yaw)]);depth=np.cross(right,up)
T=.5;L=np.pi*.12/2
for ax,name in zip(axs.flat,['rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far']):
    d=json.loads((HERE/'preview-data'/f'{name}.json').read_text(encoding='utf8'));raw=np.frombuffer(gzip.decompress(base64.b64decode(d['binary'])),dtype='<f4');arrays={k:raw[l['offset']:l['offset']+np.prod(l['shape'])].reshape(l['shape']) for k,l in d['layout'].items()}
    ts=np.array(d['times']);k=np.clip(np.searchsorted(ts,T)-1,0,len(ts)-2);h=ts[k+1]-ts[k];u=(T-ts[k])/h
    q=(2*u**3-3*u*u+1)*arrays['q'][k]+(u**3-2*u*u+u)*h*arrays['v'][k]+(-2*u**3+3*u*u)*arrays['q'][k+1]+(u**3-u*u)*h*arrays['v'][k+1]
    scalar=(1-u)*arrays['strain'][k]+u*arrays['strain'][k+1];ref=np.array(d['reference']);world=q*np.array([1,1,-1]);center=world.mean(0);p=world-center;xy=np.column_stack([p@right,p@up]);z=p@depth
    ax.set_facecolor('#111b24');ax.set_aspect('equal');ax.set_xlim(-1.12,1.12);ax.set_ylim(-.94,.94);ax.axis('off')
    for s,color in [(L,'#468f85'),(-L,'#a1814b')]:
        for a in np.arange(-2,2.1,.5):
            for points in [np.array([[-2,a,-s],[2,a,-s]]),np.array([[a,-2,-s],[a,2,-s]])]:
                pp=points-center;line=np.column_stack([pp@right,pp@up]);ax.plot(*line.T,color=color,lw=.5,alpha=.35,zorder=0)
    faces=[f for f in d['faces'] if np.max(ref[f,1])<=1e-9]+d['cutFaces'];order=sorted(range(len(faces)),key=lambda i:np.mean(z[faces[i]]))
    polygons=[xy[faces[i]] for i in order];values=np.array([np.mean(scalar[faces[i]]) for i in order]);colors=palette(np.clip(values/d['strainMax'],0,1))
    collection=PolyCollection(polygons,facecolors=colors,edgecolors=(.08,.12,.18,.25),linewidths=.25);ax.add_collection(collection)
    ax.set_title(d['label']+'  ·  '+('c = 1' if d['c']==1 else 'SI'),color='#e2edf1',fontsize=13,pad=10)
    ax.text(.02,.03,'真实几何比例 · Y 正半隐藏',transform=ax.transAxes,color='#a3b7c4',fontsize=9)
    sm=plt.cm.ScalarMappable(norm=Normalize(0,d['strainMax']),cmap=palette);cb=fig.colorbar(sm,ax=ax,orientation='horizontal',fraction=.04,pad=.01,shrink=.75);cb.ax.tick_params(colors='#b6c7d0',labelsize=8);cb.set_label('最大主应变幅度（各组独立色标）',color='#a8bbc8',fontsize=9);cb.outline.set_visible(False)
fig.suptitle('四组连续介质 · τ = 0.50 s\n连续门内坐标中的材料形状，非光线追踪画面',color='#e2edf1',fontsize=17)
fig.savefig(HERE/'preview-overview.png',dpi=160,facecolor=fig.get_facecolor());plt.close(fig)
print(HERE/'preview-overview.png')
