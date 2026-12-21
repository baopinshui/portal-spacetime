import pathlib,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
HERE=pathlib.Path(__file__).resolve().parent
font=pathlib.Path('C:/Windows/Fonts/msyh.ttc')
if font.exists():font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams['axes.unicode_minus']=False
data=json.loads((HERE/'results_summary.json').read_text());rows=data['cases'];soft=rows[:3];hard=rows[3:];x=np.array([-1,0,1])
fig,ax=plt.subplots(2,2,figsize=(11,7.7),constrained_layout=True)
for a,r,title,color in [(ax[0,0],soft,'软材料：末态自转','#d88237'),(ax[0,1],hard,'普通刚度：末态自转','#208fa2')]:
 w=np.array([z['omega_rad_s'] for z in r]);a.plot(x,w,'o-',color=color);a.axhline(0,color='#888',lw=.8);a.set_title(title);a.set_ylabel('ω / (rad/s)');a.set_xlabel('径向偏移 δ / m');a.set_xticks(x);a.ticklabel_format(axis='y',style='sci',scilimits=(0,0));a.grid(alpha=.2)
for r,name,color in [(soft,'软材料','#d88237'),(hard,'普通刚度','#208fa2')]:
 ax[1,0].plot(x,[z['speed_m_s'] for z in r],'o-',label=name,color=color)
 strain=[max(abs(z['strain_min']),abs(z['strain_max'])) if 'strain_min' in z else z['max_strain'] for z in r]
 ax[1,1].semilogy(x,strain,'o-',label=name,color=color)
ax[1,0].set_title('末态质心速度');ax[1,0].set_ylabel('m/s');ax[1,1].set_title('全程最大主应变幅度');ax[1,1].set_ylabel('无量纲')
for a in ax[1]:a.set_xlabel('径向偏移 δ / m');a.set_xticks(x);a.grid(alpha=.2);a.legend()
fig.suptitle('国际单位制：R = 2 m，轴距 3 m，门中心 0.4 m/s\n正自转与门翻转同向；软材料为三维非线性 FEM，普通刚度为小形变模态模型',fontsize=13)
fig.savefig(HERE/'SI-comparison.png',dpi=170);plt.close(fig)
fig,axes=plt.subplots(1,3,figsize=(11,3.8),constrained_layout=True)
for a,(label,c) in zip(axes,data['soft_convergence'].items()):
 a.plot([12,24,48],[c['omega_12'],c['omega_24'],c['omega_48']],'o-',color='#d88237');a.set_title(label);a.set_xlabel('每边单元数');a.set_xticks([12,24,48]);a.grid(alpha=.2);a.ticklabel_format(axis='y',style='sci',scilimits=(0,0))
axes[0].set_ylabel('ω / (rad/s)');fig.suptitle('软材料空间加密对照（共同最大时间步长 1/300 s）');fig.savefig(HERE/'SI-convergence.png',dpi=170);plt.close(fig)
print('Scientific figures written.')
