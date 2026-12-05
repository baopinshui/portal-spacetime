"""Validate completed production files, package readers, and write the SI report."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import pathlib,json,time,hashlib,shutil,subprocess,sys
import numpy as np,h5py
from coast import prepare
from reader import restore_at
HERE=pathlib.Path(__file__).resolve().parent
LABELS=['near','center','far']
def read(root):return json.loads((root/'summary.json').read_text())

def main():
 started=time.perf_counter();validation={};rows=[];convergence={}
 for label,offset in zip(LABELS,[-1,0,1]):
  root=HERE/'results'/f'soft_{label}_n48_fine_dt';path=root/'simulation.h5'
  while not (root/'process_timing.json').exists():
   if time.perf_counter()-started>7200:raise TimeoutError('Production result did not finish.')
   time.sleep(10)
  s=read(root);diag=json.loads((root/'diagnostics.json').read_text())
  tail=[r for r in diag if r['t']>=s['t']-4-1e-8]
  settled=all(r.get('nonrigid_v_rms',1)<2e-4 and r.get('nonrigid_v_max',1)<1e-3 and r['max_s']<-np.pi*.12/2 for r in tail)
  assert len(tail)>=20 and settled
  s.update(settled=True,settle_validation=dict(duration_s=4,rms_threshold_m_s=2e-4,max_threshold_m_s=1e-3,automatic_early_stop=False))
  with h5py.File(path,'r+') as f:
   cfg=json.loads(f.attrs['config_json']);assert cfg['n']==48
   t=f['trajectory/tau'][:];nv=49**3
   assert len(t)==3241 and abs(t[-1]-48)<1e-9 and f['trajectory/q'].shape==(3241,nv,3)
   state=f['final/state'][:];assert np.isfinite(state).all() and np.array_equal(state[:3*nv].reshape(-1,3),f['trajectory/q'][-1]) and np.array_equal(state[3*nv:6*nv].reshape(-1,3),f['trajectory/v'][-1])
   f.attrs['summary_json']=json.dumps(s);tau=float(t[-2]);q=f['trajectory/q'][-2];v=f['trajectory/v'][-2]
  (root/'summary.json').write_text(json.dumps(s,indent=2))
  with restore_at(path,tau,gpu=True) as solver:
   replay=max(float(abs(solver.q-q).max()),float(abs(solver.v-v).max()));assert replay<2e-11
  continuation=prepare(path);validation[label]=dict(frames=3241,nodes=nv,full_final_state_finite=True,final_qv_matches=True,checkpoint_replay_error=replay,continuation=continuation)
  n12=read(HERE/'results'/f'soft_{label}_n12_fine_dt');n24=read(HERE/'results'/f'soft_{label}_n24_fine_dt');n24old=read(HERE/'results'/f'soft_{label}_n24')
  w12,w24,w48=[-z['omega_rest_chart'][1] for z in [n12,n24,s]]
  p=float(np.log2(abs((w24-w12)/(w48-w24)))) if (w24-w12)*(w48-w24)>0 else None
  conv=dict(omega_12=w12,omega_24=w24,omega_48=w48,delta_omega_48_24=w48-w24,relative_omega_48_24=abs((w48-w24)/w48),observed_order=p,omega_richardson_estimate=w48+(w48-w24)/(2**p-1) if p and p>0 else None,delta_speed_48_24=float(np.linalg.norm(s['center_velocity'])-np.linalg.norm(n24['center_velocity'])),omega_time_refinement_n24=w24+n24old['omega_rest_chart'][1])
  convergence[label]=conv
  rows.append(dict(material='soft',label=label,offset_m=offset,speed_m_s=float(np.linalg.norm(s['center_velocity'])),omega_rad_s=w48,wall_seconds=s['wall_seconds'],nonrigid_v_rms=s['nonrigid_v_rms'],strain_min=s['peak_min_stretch']-1,strain_max=s['peak_max_stretch']-1,config=cfg,root=str(root),energy_error=s['max_energy_relative_error']))
  print('validated',label,flush=True)
 for label,offset in zip(LABELS,[-1,0,1]):
  root=HERE/'results'/f'hard_{label}_p16_dt240';s=read(root);forcing=json.loads((HERE/'results'/f'hard_{label}'/'forcing_timing.json').read_text())
  rows.append(dict(material='hard',label=label,offset_m=offset,speed_m_s=s['speed'],omega_rad_s=s['omega_world'],wall_seconds=s['elastic_wall_seconds']+forcing['wall_seconds'],feedback_wall_seconds=s['feedback_audit']['feedback_fine']['wall_seconds'],nonrigid_v_rms=s['nonrigid_v_rms_final'],max_strain=s['max_principal_strain'],root=str(root)))
 out=dict(units='m,s,kg',c_m_s=299792458.,density_kg_m3=1000.,body_mass_kg=1000*.88**3,cases=rows,soft_convergence=convergence,validation=validation)
 (HERE/'results_summary.json').write_text(json.dumps(out,indent=2));(HERE/'production_validation.json').write_text(json.dumps(validation,indent=2))
 subprocess.run([sys.executable,'make_preview.py'],cwd=HERE,check=True)
 subprocess.run([sys.executable,'check_preview.py'],cwd=HERE,check=True)
 subprocess.run([sys.executable,'plot_results.py'],cwd=HERE,check=True)
 hardaudit=json.loads((HERE/'hard_convergence.json').read_text());hardtime=json.loads((HERE/'hard_pipeline_timing.json').read_text());softtime=json.loads((HERE/'soft_pipeline_timing.json').read_text())
 text=['SI 国际单位制传送门固体实验','', '结果（正自转与门翻转同向；数值末位不代表精度认证）：','材料\t偏移/m\t出射速度/(m/s)\t自转/(rad/s)\t主计算用时/s']
 for r in rows:text.append(f"{r['material']}\t{r['offset_m']:+d}\t{r['speed_m_s']:.10g}\t{r['omega_rad_s']:+.10g}\t{r['wall_seconds']:.2f}")
 text+=['','共同几何与材料约定：','R=2 m，a=0.3 m，h=0.12 m，转轴距中心 3 m，门中心 0.4 m/s。','半宽 0.44 m 的方块最初静止；三组偏移 −1、0、+1 m，均从 τ=−6 s 算至 48 s。','密度 1000 kg/m³，初始质量 681.472 kg。默认有限厚、等门固有时、无空间位移记忆度规。','soft：μ=180 Pa、μv=100 Pa；hard：μ=4.5 GPa、μv=2.5 GPa；λ=0，松弛时间 0.4 s。','低频纵波速分别 0.6 m/s 和 3000 m/s，冻结松弛变量时约 0.74833 m/s 和 3741.66 m/s。','这两套均为构造的黏弹性材料，不是某种实际合金的标定。没有断裂、热膨胀、接触或自引力。','', '计算与大常数：','时间始终用秒、坐标用米、速度用 m/s。使用 ε=1/c²，并解析计算 ν=(N²−1)/ε。','先将 L+c² 写成 −Uℓ−r/(ℓ+1)，r=ν−|v+β|²，ℓ²=1+εr，避免两个约 10^17 的数相减。','稳定有限 c 求解器在 c=1 时与原相对论求解器一致；在真实光速下与牛顿极限全状态对照相差 1.7e−13。','第一组 soft 正式结果采用有限 c 方程；另外两组采用经过对照的牛顿极限。参数文件逐组明确记录。','soft 保留完整三维非线性弹性与松弛变量：48³ 六面体，117649 节点，884736 积分点，双精度 GPU，SSPRK3，dt≤1/300 s。','hard 采用小形变展开：整体有限平动/转动 + 16 阶 Legendre 弹性位移场，575 弹性模态，矩阵指数推进，外力采样 1/240 s。','本次 λ=0 且载荷不依赖 y，在线性阶可以精确约去 y 依赖；并非只跟踪表面或八个顶点。','额外求解了弹性位移、速度与转动惯量变化对质心和转动的一阶反馈。高阶材料非线性仍未包含。','普通刚度组的小形变约 10^−9；相对论材料修正由 μ/(ρc²) 等无量纲比控制，约 10^−10，远低于本次空间截断误差。','', '软材料空间与时间收敛：']
 for label,c in convergence.items():text.append(f"{label}: n12/n24/n48 自转 = {c['omega_12']:.10g} / {c['omega_24']:.10g} / {c['omega_48']:.10g}; 相邻差 {c['relative_omega_48_24']:.3%}; 观察阶数 {c['observed_order']}; n24 时间加密差 {c['omega_time_refinement_n24']:.3g} rad/s。")
 text+=['这里的相邻网格差是误差指示，不是严格误差上界；Richardson 数值另存 JSON，不能当作额外高分辨率实算。','', '普通刚度收敛与近似：']
 for label,a in hardaudit.items():
  c=a['convergence'];d=a['feedback_fine']['final_correction'];text.append(f"{label}: p12→p16 位移场最大体积 RMS 差 {c['p12_vs_p16_max_displacement_rms_m']:.3g} m；dt 减半差 {c['dt120_vs_dt240_max_displacement_rms_m']:.3g} m；弹性反馈使末态角速度改动 {-d[5]:.3g} rad/s。")
 text+=['体积力积分 10→14 阶的整体末态差在 10^−12 量级。弹性反馈本身也做了采样加密。','末态模态速度约 10^−20 m/s 是线性模型内的衰减结果，不代表真实材料或非线性理论达到这个精度。','', '末态与续接：']
 for label,v in validation.items():text.append(f"soft {label}: 完整状态恢复重放误差 {v['checkpoint_replay_error']:.3g}；解析旋转续接位置最大跳变 {v['continuation']['position_jump_max']:.3g} m、速度 RMS 接缝 {v['continuation']['velocity_jump_rms']:.3g} m/s。")
 text+=['所有 soft 组最后连续 4 s 均通过 RMS<2e−4 m/s、最大残差<1e−3 m/s 的平稳判据，完整数值状态仍保留。','hard_reader 在末态后继续解析推进残余模态；coast.py 的 soft 续接仅供视觉播放，不代替非线性内部状态。','', '用时：',f"soft 三组正式求解器累计 {sum(r['wall_seconds'] for r in rows if r['material']=='soft'):.2f} s。",f"soft 完整批次（含低分辨率与有限 c 对照）{softtime['wall_seconds']:.2f} s。",f"hard 空间/时间收敛批次合计 {hardtime['wall_seconds']:.2f} s；一阶反馈两种采样的三组计算另计 {sum(a[k]['wall_seconds'] for a in hardaudit.values() for k in ['feedback_coarse','feedback_fine']):.2f} s。",'不同批次有并行执行，不能把所有用时相加当作实际墙钟时长。读写、验证和打包另计。','', '数据与复现：','results/soft_*_n48_fine_dt/simulation.h5：60 Hz 全节点 q、v；2 s 间隔完整 q、v、Z、heat 检查点；最终完整状态。','results/hard_*_p16_dt240/simulation.h5：240 Hz 整体状态、575 模态的位移/速度/Maxwell 变量、模态热量、特征基、外力与一阶整体反馈。','hard 的每模态热量保留总耗散，未单独恢复局部温度场；模型本来就不含热膨胀。','坐标为共同门时下的内禀坐标；reader.world_events 只映射外部节点，门内节点返回 NaN，因为门内没有唯一的外部三维位置。','soft 例：reader.restore_at(path, tau, gpu=True)；轨迹插值 reader.sample；末态后视觉续接 coast.sample。','hard 例：hard_reader.sample(path,t,material_points,gradients=True)，返回 q、v、应变和应力；state_at 返回完整模态状态。','单位：mass_weights 是参考体积权重，乘 density 才是 kg；soft 能量与动量积分输出也需乘 density；heat 是 J/kg。','source 保存本轮源码及哈希；source-finite-c/run.py 保存第一组正式运行时的驱动版本。','SI-preview.html 是自包含表面预览，只做了静态完整性和 JavaScript 语法检查，未进行浏览器视觉验收。']
 (HERE/'SI-report.txt').write_text('\n'.join(text),encoding='utf8')
 source=HERE/'source';source.mkdir(exist_ok=True);manifest={}
 for file in HERE.iterdir():
  if file.is_file() and file.suffix in ['.py','.cpp','.cmd','.dll']:
   shutil.copy2(file,source/file.name);manifest[file.name]=hashlib.sha256(file.read_bytes()).hexdigest()
 (source/'SHA256.json').write_text(json.dumps(manifest,indent=2))
 (HERE/'package_timing.json').write_text(json.dumps(dict(wall_seconds=time.perf_counter()-started,status='complete'),indent=2))
 print('PACKAGING COMPLETE',flush=True)

if __name__=='__main__':main()
