from pathlib import Path
import json,hashlib,shutil,subprocess,sys
import numpy as np,h5py
O=Path(__file__).resolve().parent;H=O/'highres';R=O.parent
subprocess.run([sys.executable,str(O/'highres_verify_restore.py')],check=True)
names=['rel_center','soft_center','hard_center','rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far','dust_rel_flip','dust_si_flip','dust_rel_roll','dust_si_roll']
special={'hard_center':'hardflip/results/hard_center_p16_dt240/simulation.h5','si_hard_roll':'hardroll/results/hard_p16_dt480/simulation.h5','dust_rel_roll':'dust-roll/results/relativistic/simulation.h5','dust_si_roll':'dust-roll/results/si/simulation.h5'}
records=[]
for name in names:
 p=H/special.get(name,f'production/{name}/simulation.h5');assert p.exists(),p
 with h5py.File(p) as f:
  summary=json.loads(f.attrs['summary_json']);cfg=json.loads(f.attrs.get('config_json','{}'))
  if 'hard' in name:assert summary['first_order_elastic_feedback']
  elif 'dust' not in name:assert f.attrs['complete']
  rec=dict(id=name,path=str(p),bytes=p.stat().st_size,metric='common-motion-flat',a=.3,h=.6/np.pi,summary=summary,config=cfg)
  if name in ['rel_roll','si_soft_roll']:
   rows=json.loads(p.with_name('diagnostics.json').read_text());L0=rows[0]['angular_momentum'][2]
   rec['axial_symmetry_check']=dict(initial_canonical_Lz=L0,max_canonical_Lz_drift=max(abs(r['angular_momentum'][2]-L0) for r in rows))
  records.append(rec)
fem=json.loads((H/'fem-convergence.json').read_text());dust=json.loads((H/'dust-quality.json').read_text());modalflip=json.loads((H/'hardflip/hard_convergence.json').read_text());modalroll=json.loads((H/'hardroll/hard_audit.json').read_text())
report=dict(status='complete',scenes=records,validation=dict(fem=fem,dust=dust,hardflip=modalflip,hardroll=modalroll),space_time_error_note='Observed resolution and time-step comparisons, not rigorous continuum error bounds.',metric_source_sha256=hashlib.sha256((R/'proper-portal/core.js').read_bytes()).hexdigest())
(H/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
src=H/'source';src.mkdir(exist_ok=True)
for kind in ['rel','soft']:
 (src/kind).mkdir(exist_ok=True)
 for ext in ['*.py','*.cpp','*.dll','*.cmd']:
  for p in (O/kind).glob(ext):shutil.copy2(p,src/kind/p.name)
for p in O.glob('highres_*.py'):shutil.copy2(p,src/p.name)
lines=['新度规十一场景：完整高精度计算','',f'共同几何：R=2，a=0.3，h={.6/np.pi:.16g}，L=a。','保留原本构关系；两组SI硬材料为经过收敛与残差检查的小应变模态模型。','五组有限元：48³单元、117649节点、884736积分点，CUDA float64；每秒保存60帧，完整检查点间隔2秒。','三组翻转有限元完整计算至τ=48秒；两组滚转有限元完整计算至τ=60秒。','两组硬材料：16阶，翻转575模态/240Hz，滚转7359模态/480Hz；均包含形变的一阶整体反馈。','翻转尘埃：129×129轨迹，沿Y平移恢复立方体；出门后解析延续；附40位传递函数、50位独立复核。','滚转尘埃：解析世界线模板，可恢复65³参考标签及任意时刻。','','有限元空间与时间复核（位置RMS差，米）：']
for name,v in fem.items():
 lines.append(f"{name}: n24→48，过门段 {v['spatial_n24_vs_n48']['passage_max_position_rms']:.6g}，全程 {v['spatial_n24_vs_n48']['whole_run_max_position_rms']:.6g}；dt/2 {v['temporal_dt300_vs600_n24']['max_position_rms']:.6g}")
 lines.append(f"  末态角速度向量网格差：{v['final_observables']['omega_rest_chart']['difference_norm']:.6g} rad/s；微小自旋不能按输出的全部小数位理解。")
lines+=['','正式结果：']
for rec in records:
 s=rec['summary'];speed=s.get('speed',s.get('final_center_speed_corrected',s.get('final_speed')))
 if speed is None and 'center_velocity' in s:speed=float(np.linalg.norm(s['center_velocity']))
 lines.append(rec['id']+'：'+rec['path'])
 if speed is not None:lines.append(f'  末态整体速率：{speed:.12g}')
 if 'max_energy_relative_error' in s:lines.append(f"  最大相对能量漂移：{s['max_energy_relative_error']:.6g}")
lines+=['','精度口径：网格、步长与模态复核是观测到的数值差，不是严格的全时空误差上界。','完整机器可读汇总见manifest.json；各结果HDF5可恢复状态与场。FEM恢复入口为上一级highres_reader.py；硬材料和滚转尘埃恢复函数随各求解器保存。','预览仅展示统一门坐标下的形状演化，不包含正式光线追踪成片。','原11场景定义和视频镜头/剪辑设置继续保存在上一级eleven-scenes.json和recipes。']
(H/'REPORT.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')
shutil.copy2(O/'eleven-scenes.json',H/'eleven-scenes.json')
subprocess.run([sys.executable,str(O/'highres_plot.py')],check=True)
print('COMPLETE: 11 high-resolution results catalogued.')
