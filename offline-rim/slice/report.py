"""Compare the final reference-area damage and connected material in both runs."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np


def analyze(path):
    import h5py
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    meta=json.loads((path/'status.json').read_text(encoding='utf8'))
    with h5py.File(path/'slice.h5','r') as f:
        tri,ref,q,d=(f[k][i] for k,i in [('triangles',slice(None)),('reference_xz',slice(None)),
                                         ('q',-1),('damage',-1)])
        t=f['time'][:]
        velocity=(q.astype('f8')-f['q'][-3])/(t[-1]-t[-3])
    assert meta['status']=='completed' and np.isclose(t[-1],meta['target']) and np.all(np.diff(t)>0)
    area=meta['dx']**2/2
    assert np.isclose(np.sum(d==1)*area,meta['latest']['failed_area'])
    weights=np.bincount(tri.ravel(),minlength=len(q)).astype('f8')
    weights/=weights.sum()
    live=tri[d<1];edges=np.vstack([live[:,[0,1]],live[:,[1,2]]])
    graph=coo_matrix((np.ones(len(edges),bool),edges.T),shape=(len(q),len(q))).tocsr()
    n,labels=connected_components(graph,directed=False)
    masses=np.bincount(labels,weights=weights)
    major=[]
    for label in np.argsort(masses)[::-1][:2]:
        mask=labels==label
        major.append(dict(mass_fraction=masses[label],exit_fraction=weights[mask&(q[:,2]<0)].sum()/masses[label],
                          final_normal_speed=float(np.average(velocity[mask,1],weights=weights[mask]))))
    damage=d>0
    centers=ref[tri[damage]].mean(axis=1)
    return dict(case=path.name,n=meta['grid'],speed=meta['speed'],dx_mm=meta['dx']*1e3,
                t=t[-1],**meta['latest'],worst_sampled_energy_error=meta['worst_sampled_energy_error'],
                major_mass_fractions=np.sort(masses)[-3:][::-1].tolist(),
                major_components=major,
                components_above_one_percent=int(np.sum(masses>.01)),
                exit_mass_fraction=weights[q[:,2]<0].sum(),
                max_reference_damage_depth_mm=1e3*(centers[:,1].max()-ref[:,1].min())), d


def plot(file, dest):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    from matplotlib.cm import ScalarMappable
    plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False})
    data=np.load(file)
    fig,axs=plt.subplots(2,3,figsize=(11,6.7),layout='constrained')
    cmap=LinearSegmentedColormap.from_list('damage',['#e5efee','#88c5bf','#eabf71','#bf503f','#70283b'])
    for row,prefix in enumerate(['fast','slow']):
        for col,n in enumerate([64,128,192]):
            ax=axs[row,col];damage=data[prefix+str(n)]
            i,j=np.indices((n,n)).reshape(2,-1);f=(i+j)%2;s=n+1
            a=i*s+j+f*s;b=a+(1-2*f)*s;c=a+1;d=b+1
            tri=np.stack([np.stack([a,b,c],axis=1),np.stack([d,c,b],axis=1)],axis=1).reshape(-1,3)
            xy=np.moveaxis(np.indices((s,s)),0,-1).reshape(-1,2)*(.88/n)*100
            xy[:,0]-=44
            polys=PolyCollection(xy[tri],facecolors=cmap(damage),edgecolors='none',antialiased=False)
            ax.add_collection(polys);ax.axvline(0,ls=':',color='#44525a',lw=.8)
            if row:ax.set_xlim(-5,12);ax.set_ylim(0,12)
            else:ax.set_xlim(-44,44);ax.set_ylim(0,88)
            ax.set_aspect('equal');ax.set_title(f'{880/n:.2f} mm',fontsize=11)
            ax.set_xlabel('距门沿径向位置  (cm)')
            if col==0:
                ax.set_ylabel(('3 m/s · 1.5 s' if row==0 else '0.1 m/s · 20 s')+'\n距迎门前缘深度  (cm)')
    fig.suptitle('终时损伤在凝胶初始截面上的位置',fontsize=17)
    fig.colorbar(ScalarMappable(norm=Normalize(0,1),cmap=cmap),ax=axs,shrink=.66,label='材料损伤 D')
    fig.savefig(dest,dpi=180);plt.close(fig)


def report(root,plot_python):
    rows=[];maps={}
    for prefix in ['fast','slow']:
        for n in [64,128,192]:
            row,d=analyze(root/(prefix+str(n)));rows.append(row);maps[row['case']]=d
    (root/'对照数据.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        data=Path(tmp)/'fields.npz'
        np.savez(data,**maps)
        subprocess.run([plot_python,str(Path(__file__).resolve()),'--plot',str(data),str(root/'损伤对照.png')],check=True)
    table=''.join(f"""<tr><td>{r['speed']:g}</td><td>{r['dx_mm']:.3f}</td>
    <td>{r['onset']['time']:.4f}</td><td>{r['failure']['time']:.4f}</td>
    <td>{100*r['failed_area']/.88**2:.3f}%</td><td>{r['fracture']:.2f}</td>
    <td>{100*r['exit_mass_fraction']:.1f}%</td><td><a href="{r['case']}/预览.html">播放</a></td></tr>""" for r in rows)
    fast,slow=rows[2],rows[5]
    page=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>凝胶穿越门沿 · 直径切片对照</title><style>
    *{{box-sizing:border-box}}body{{font:16px/1.6 "Microsoft YaHei",sans-serif;background:#f4f7f5;color:#193638;margin:32px auto;padding:0 20px;max-width:1080px}}h1{{line-height:1.2}}
    .scroll{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap}}td,th{{padding:8px;text-align:right;border-bottom:1px solid #ccd8d5}}
    th{{font-size:13px}}tr:nth-child(3n){{background:#e4eeeb}}a{{color:#11625d}}img{{width:100%}}
    nav a{{display:inline-block;padding:8px 14px;background:#165952;color:#fff;margin:4px 8px 4px 0;text-decoration:none;border-radius:5px}}</style>
    <h1>凝胶穿越门沿</h1><p>0.88 m 凝胶方块沿门法向自由入射，前缘起始间距 0.20 m。直径切片采用静止新度规，R = 2 m、a = 0.09 m、h = 2a/π。</p>
    <nav><a href="fast192/预览.html">3 m/s · 播放 1.5 s</a><a href="slow192/预览.html">0.1 m/s · 播放 20 s</a></nav>
    <p>最细网格的高速组形成贯穿损伤带，出口侧和入口侧的两个主块分别占初始质量的 {fast['major_mass_fractions'][0]*100:.1f}% 和 {fast['major_mass_fractions'][1]*100:.1f}%。
    低速组在前缘局部开裂，最大连通块占 {100*slow['major_mass_fractions'][0]:.3f}%，终时在入口侧以约 {100*slow['major_components'][0]['final_normal_speed']:.1f} cm/s 沿法向退离门框。</p>
    <h2>网格对照</h2><div class="scroll"><table><thead><tr><th>初速 (m/s)</th><th>网格 (mm)</th><th>首次损伤 (s)</th><th>首次完全失效 (s)</th>
    <th>完全失效面积占比</th><th>断裂耗散 (J/m)</th><th>终时出口侧质量</th><th>回放</th></tr></thead><tbody>{table}</tbody></table></div>
    <p>面积按初始截面计，出口侧按嵌入坐标 w &lt; 0 的节点质量计。能量按单位厚度给出。各组均使用同一套平面应变凝胶参数，损伤 D 从 0 增至 1 时单元失去承载能力。</p>
    <p>对门面上一块保持固有距离的凝胶做纯弯曲校验，最细网格测得的最大虚假等效应变为 0.000108，起损阈值为 0.10。网格加密后高速组两块主体的质量比例接近，断裂耗散仍在增加，裂带细节仍有网格依赖。二维平面应变近似省略了圆周方向的形变。</p>
    <img src="损伤对照.png" alt="两种速度各三档网格的终时损伤原位分布"><p>上排显示整个方块，下排放大迎门前缘。虚线穿过门沿中心，图中位置均取自材料初态。</p></html>'''
    (root/'切片对照.html').write_text(page,encoding='utf8')


if __name__=='__main__':
    if sys.argv[1]=='--plot':plot(sys.argv[2],sys.argv[3])
    else:report(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else sys.executable)
