import pathlib,json,gzip,base64,re
import numpy as np,h5py
from reader import surface_faces
HERE=pathlib.Path(__file__).resolve().parent;data=[]
for label,offset in [('near',-1),('center',0),('far',1)]:
    root=HERE/'results'/f'production_axis15_{label}_n48'
    with h5py.File(root/'simulation.h5') as f:
        cfg=json.loads(f.attrs['config_json']);summary=json.loads(f.attrs['summary_json']);n=cfg['n'];display_n=16;stride=n//display_n
        k,j,i=np.meshgrid(np.arange(display_n+1),np.arange(display_n+1),np.arange(display_n+1),indexing='ij');grid=np.stack([i,j,k],-1).reshape(-1,3)
        surface=np.flatnonzero(np.any((grid==0)|(grid==display_n),axis=1));g=grid[surface]*stride;ix=g[:,0]+(n+1)*(g[:,1]+(n+1)*g[:,2])
        lookup=np.full((display_n+1)**3,-1,dtype=int);lookup[surface]=np.arange(len(surface));faces=lookup[surface_faces(display_n)]
        ts=f['trajectory/tau'][:];frames=list(range(0,len(ts),6))
        if frames[-1]!=len(ts)-1:frames.append(len(ts)-1)
        q=np.stack([f['trajectory/q'][k][ix] for k in frames]).astype('<f4');v=np.stack([f['trajectory/v'][k][ix] for k in frames]).astype('<f4')
        blob=base64.b64encode(gzip.compress(np.concatenate([q.ravel(),v.ravel()]).tobytes(),6)).decode()
        data.append(dict(name=label,label='外轴 1.5R · 门速 0.4c',offset=offset,geom=cfg['geometry'],summary=summary,diag=json.loads((root/'diagnostics.json').read_text()),times=ts[frames].tolist(),nv=len(ix),frames=len(frames),faces=faces.tolist(),binary=blob,physics_n=n,display_n=display_n))
        print('preview packed',label,flush=True)
html=(HERE/'preview-template.html').read_text(encoding='utf8')
html=html.replace('低分辨率对照','高分辨率计算').replace('低分辨率预试验','高分辨率计算').replace('这是用于筛选下一轮计算的低分辨率预试验。','这是每边 48 个实体单元的正式结果。')
html=html.replace('这是用于筛选下一轮计算的高分辨率计算。','这是每边 48 个实体单元的正式结果。')
html=html.replace('尚未完成这套材料的空间网格收敛检验。','网格和时间步长对照见 high-resolution-report.txt。预览抽取部分表面节点显示；原始文件以 60 Hz 保存完整 117649 个节点的轨迹。')
html=html.replace('已载入低分辨率对照的实际计算结果。','已载入高分辨率实际计算结果；预览表面网格做了抽样。')
html=html.replace('统计使用质心静止系的能量中心。','统计使用质心静止系的能量中心。每组的解析惯性续接均记录了位置与速度接缝误差，并保留完整 FEM 状态。')
html=html.replace('每 0.4','每 0.2').replace('results/causal_*_n12','results/production_axis15_*_n48')
html=re.sub(r'<p>外部轴的方体最初静止，.*?</p>','<p>三组方体最初静止，转轴距门中心 1.5R = 3，门中心速度 0.4c；偏移分别为 -1、0、+1。初始时刻 τ = -6，全部材料都在入口外侧。</p>',html)
html=html.replace('__DATA__',json.dumps(data,separators=(',',':'),ensure_ascii=False))
(HERE/'high-resolution-preview.html').write_text(html,encoding='utf8')
print('preview bytes',len(html.encode()))
