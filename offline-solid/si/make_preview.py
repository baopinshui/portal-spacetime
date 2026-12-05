import pathlib,json,gzip,base64,re
import numpy as np,h5py
from reader import surface_faces
from hard_elastic import shapes
from hard_rigid import basis
HERE=pathlib.Path(__file__).resolve().parent
M=16;k,j,i=np.meshgrid(np.arange(M+1),np.arange(M+1),np.arange(M+1),indexing='ij');grid=np.stack([i,j,k],-1).reshape(-1,3)
surface=np.flatnonzero(np.any((grid==0)|(grid==M),axis=1));lookup=np.full((M+1)**3,-1,dtype=int);lookup[surface]=np.arange(len(surface));faces=lookup[surface_faces(M)]
A=grid[surface]*(.88/M)-.44
data=[]
for material in ['soft','hard']:
 for label,offset in [('near',-1),('center',0),('far',1)]:
  root=HERE/'results'/(f'soft_{label}_n48_fine_dt' if material=='soft' else f'hard_{label}_p16_dt240')
  s=json.loads((root/'summary.json').read_text());diag=json.loads((root/'diagnostics.json').read_text())
  with h5py.File(root/'simulation.h5') as f:
   if material=='soft':
    cfg=json.loads(f.attrs['config_json']);n=cfg['n'];g=grid[surface]*(n//M);ix=g[:,0]+(n+1)*(g[:,1]+(n+1)*g[:,2]);alltimes=f['trajectory/tau'][:];fi=np.arange(0,len(alltimes),6)
    q=np.stack([f['trajectory/q'][z][ix] for z in fi]);v=np.stack([f['trajectory/v'][z][ix] for z in fi]);ts=alltimes[fi];geom=cfg['geometry'];description='48³ 六面体单元 · 117649 节点 · 非线性黏弹性'
    s['peak_strain']=max(abs(s['peak_min_stretch']-1),abs(s['peak_max_stretch']-1))
   else:
    alltimes=f['t'][:];fi=np.arange(0,len(alltimes),24);ts=alltimes[fi];Y=f['rigid_state'][fi]+f['rigid_first_order_correction'][fi];S=f['elastic_state'][fi];U=f['eigenvectors'][:];p=s['polynomial_order'];B=shapes(A[:,[0,2]],p);nb=B.shape[1];coef=np.einsum('tmk,bm->tbk',S[:,:,:2],U);qq=[];vv=[]
    for y,c in zip(Y,coef):
     u=np.column_stack([B@c[:nb,0],B@c[nb:,0]]);ud=np.column_stack([B@c[:nb,1],B@c[nb:,1]]);R=basis(y[4]);r=(A[:,[0,2]]+u)@R.T
     pos=A.copy();pos[:,[0,2]]=y[:2]+r;vel=np.zeros_like(pos);vel[:,[0,2]]=y[2:4]+ud@R.T+y[5]*np.column_stack([r[:,1],-r[:,0]]);qq.append(pos);vv.append(vel)
    q=np.array(qq);v=np.array(vv);geom=dict(axis_distance=3,center_gamma=1,lab_omega=.4/3)
    s.update(center_velocity=[s['center_velocity_chart'][0],0,s['center_velocity_chart'][1]],omega_rest_chart=[0,-s['omega_world'],0],nonrigid_v_rms=s['nonrigid_v_rms_final'],peak_strain=s['max_principal_strain'])
    for d,y in zip(diag,Y):
     last_s=y[1]+.44*np.abs(basis(y[4])[1]).sum()
     d.update(min_stretch=1-d['max_strain'],max_stretch=1+d['max_strain'],omega_rest_chart=[0,float(y[5]),0] if last_s<-np.pi*.12/2 else None)
    description='16 阶 Legendre 弹性场 · 575 弹性模态 · 小形变及一阶运动反馈'
   blob=base64.b64encode(gzip.compress(np.concatenate([q.ravel(),v.ravel()]).astype('<f4').tobytes(),6)).decode()
   data.append(dict(name=material+'_'+label,label='软材料' if material=='soft' else '普通刚度',material=material,offset=offset,geom=geom,summary=s,diag=diag,times=ts.tolist(),nv=len(A),frames=len(ts),faces=faces.tolist(),binary=blob,description=description,display_n=M))
  print('packed',material,label,flush=True)

template=(HERE.parent/'preview-template.html').read_text(encoding='utf8')
style=re.search(r'<style>(.*?)</style>',template,re.S).group(1)
js=re.findall(r'<script>(.*?)</script>',template,re.S)[0]
js=js.replace("s.peak_min_stretch.toFixed(3)+' – '+s.peak_max_stretch.toFixed(3)","s.peak_strain.toExponential(3)")
js=js.replace("s.nonrigid_v_rms.toExponential(2)","(d.material==='hard'?'&lt;1e−12':s.nonrigid_v_rms.toExponential(2))")
js=js.replace("r.nonrigid_v_rms.toExponential(2)","(d.material==='hard'&&r.nonrigid_v_rms<1e-12?'<1e−12':r.nonrigid_v_rms.toExponential(2))")
js=js.replace("已载入低分辨率对照的实际计算结果。","已载入保存的 SI 计算结果。普通刚度组纳米量级的形变在原比例下肉眼不可见。")
begin=js.index("$('meshinfo').textContent=");end=js.index(";$('values').textContent",begin)
js=js[:begin]+"$('meshinfo').textContent=d.description+' · R = 2 m，a = 0.3 m，h = 0.12 m · 方体半宽 0.44 m'"+js[end:]
js=js.replace("+' c'","+' m/s'")
js=js.replace("r.min_stretch.toFixed(3)+' – '+r.max_stretch.toFixed(3)","(d.material==='hard'?'1 ± '+r.max_strain.toExponential(3):r.min_stretch.toFixed(4)+' – '+r.max_stretch.toFixed(4))")
header='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>传送门固体 · SI 六组对照</title><style>'''+style+'''</style>
<main><h1>传送门中的固体：国际单位制六组对照</h1>
<p id="meshinfo"></p><p>门半径 2 m，转轴距中心 3 m，门中心速度 0.4 m/s；初始静止的方块半宽 0.44 m。真实光速 c = 299792458 m/s。</p>
<div class="controls"><label>场景 <select id="case"></select></label><button id="play">播放</button><button id="reset">回到开始</button><label>速度 <select id="rate"><option value=".25">¼ 倍</option><option value="1" selected>1 倍</option><option value="3">3 倍</option></select></label><label>视图 <select id="mode"><option value="world">两侧外部空间</option><option value="chart">连续门内坐标</option></select></label></div>
<div class="controls"><label for="time">门时 τ / s = <output id="clock">0</output></label><input id="time" type="range" step=".01" min="-6" max="48" value="-6"></div>
<div class="views" id="world"><div class="panel"><h2>运动门入口</h2><canvas id="entry"></canvas></div><div class="panel"><h2>静止门出口 · 跟随物体</h2><canvas id="exit"></canvas></div></div>
<div id="intrinsic"><h2>连续坐标中的完整材料</h2><canvas id="chart"></canvas></div><div class="values" id="values"></div><p id="status">载入保存的计算结果……</p>
<small>拖动改变视角，滚轮缩放。颜色标记材料面。外部视图在门面裁切，门内部分可在连续坐标中查看。预览抽取表面节点、以 10 Hz 储存并插值显示；完整计算数据另行保存。这是等门时切片，不是光线追踪图像。</small>
<h2>末态比较</h2><p>偏移 δ 的负号表示靠近转轴；正自转与门翻转同向。角速度单位 rad/s，周期单位 s。普通刚度组的形变未人为放大。表中的小数位不代表误差认证。</p>
<div class="tablewrap"><table><thead><tr><th>材料</th><th>δ / m</th><th>出射速度 / (m/s)</th><th>自转 ω / (rad/s)</th><th>周期 / s</th><th>最大主应变幅度</th><th>末态内部速度 RMS / (m/s)</th></tr></thead><tbody id="rows"></tbody></table></div>
<details><summary>材料、计算与保存</summary><p>密度均为 1000 kg/m³。软材料：μ = 180 Pa、松弛分支 μᵥ = 100 Pa；普通刚度：μ = 4.5 GPa、μᵥ = 2.5 GPa。松弛时间均为 0.4 s，线性 Lamé 参数 λ = 0。两者是用于对照的构造材料，不代表某种实际合金。</p>
<p>软材料采用三维非线性六面体有限元，每边 48 个单元、117649 个节点，完整节点轨迹 60 Hz 保存，并周期性保存包含内部变量和热量的全部状态。普通刚度采用 16 阶二维 Legendre 弹性场；本次对称性和 λ = 0 允许在线性阶消去 y 依赖，保留 575 个弹性模态、松弛变量、模态热量及整体运动的一阶反馈。高频弹性振动采用矩阵指数推进，完整模态状态 240 Hz 保存。</p>
<p>两类数据都可恢复各自计算模型的完整状态。普通刚度结果是受控的小形变近似，不能视为三维非线性求解器的完整状态。空间、时间收敛和近似大小见 SI-report.txt。物体全程没有接触门框。完整状态读取：reader.py（软材料）、hard_reader.py（普通刚度）。</p>
<p>计算先解析消去静质量大常数，避免 c² 相减。低速牛顿方程和稳定有限 c 方程经过完整过门轨迹对照；两者的状态差远小于网格误差。普通刚度组不显示微小内部速度为严格零。</p></details></main>
'''
html=header+'<script id="data" type="application/json">'+json.dumps(data,separators=(',',':'),ensure_ascii=False)+'</script><script>'+js+'</script></html>'
(HERE/'SI-preview.html').write_text(html,encoding='utf8')
print('preview bytes',len(html.encode()))
