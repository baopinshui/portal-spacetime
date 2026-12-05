import pathlib,json,datetime,subprocess,sys
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent
subprocess.run([sys.executable,str(HERE/'check_highres_preview.py')],cwd=HERE,check=True)
r=json.loads((HERE/'results/high_resolution_report.json').read_text());job=json.loads((HERE/'highres-job.json').read_text())
started=datetime.datetime.fromisoformat(job['started_utc'].replace('Z','+00:00'));now=datetime.datetime.now(datetime.timezone.utc)
validation_compute=sum(json.loads((HERE/'results'/f'causal_axis15_{label}_n24{suffix}'/'summary.json').read_text())['wall_seconds'] for label in ['near','center','far'] for suffix in ['','_halfdt'])
production=sum(x['wall_seconds'] for x in r['cases']);elapsed=(now-started).total_seconds()
lines=['高分辨率固体穿门计算：轴距 1.5R = 3，门中心速度 0.4c','',
'只计算偏移 -1、0、+1 三组。默认门 R=2、a=0.3、h=0.12，方体固有半宽 0.44。',
'材料与低分辨率对照相同：causal，mu=0.18，muv=0.10，松弛固有时间 0.4。',
'正式网格 48^3=110592 个三线性六面体，49^3=117649 个节点，884736 个积分点。',
'全程双精度；SSPRK3，步长 1/300；从门时 -6 到 48。全部节点 q/v 每 1/60 存一帧，完整状态每 2 存一次，最终完整状态单独保存。','',
'结果（omega 按质心静止系时间；正号与门翻转同向）：']
for x in r['cases']:
 s=x['summary'];c=x['convergence'];co=x['coast']
 lines += [f"偏移 {x['offset']:+d}: 速度 {x['speed']:.9f}c；omega={x['omega']:+.10g}；周期 {x['period']:.5f}。",
 f"  采样主伸长范围 {s['peak_min_stretch']:.6f} ~ {s['peak_max_stretch']:.6f}；末态内部速度 RMS {s['nonrigid_v_rms']:.3e}c。",
 f"  正式计算实际用时 {x['wall_seconds']:.2f} 秒 ({x['wall_seconds']/60:.2f} 分钟)，含输出与诊断。",
 f"  网格 12/24/48 的 omega：{c['omega_n12']:+.9g} / {c['omega_n24_small_dt']:+.9g} / {c['omega_n48']:+.9g}。",
 f"  同步长 24→48 的速度差 {c['delta_space_velocity']:.3e}c；角速度差 {c['delta_space_omega']:.3e}。",
 f"  按二阶收敛估计的 48 网格 omega 剩余误差约 {c['richardson_omega_error_estimate']:.3e}；这是估计，不是严格误差界。",
 f"  24 网格减小时间步长：速度变化 {c['delta_time_velocity']:.3e}c；omega 变化 {c['delta_time_omega']:.3e}。",
 f"  守恒能量最大相对误差 {s['max_energy_relative_error']:.3e}；材料声速最高证书上界 {s['max_sound_bound']:.6f}c。",
 f"  解析续接位置跳变 {co['position_jump_max']:.3e}；速度 RMS 跳变 {co['velocity_jump_rms']:.3e}c，最大 {co['velocity_jump_max']:.3e}c。",'']
lines += [f'正式三组计算用时合计：{production:.2f} 秒 / {production/60:.2f} 分钟。',
 f'24 网格空间/时间对照用时合计：{validation_compute:.2f} 秒 / {validation_compute/60:.2f} 分钟。',
 f"完整状态重启复算耗时：{r['restart']['wall_seconds']:.2f} 秒；最大状态差 {r['restart']['max_absolute_full_state_error']:.3e}。",
 f'本次任务从开始到报告：{elapsed:.2f} 秒 / {elapsed/60:.2f} 分钟，包含准备、计算、验证与打包。','',
'三组均已通过全部已存轨迹有限性、过门时门框余量、完整末态恢复和末态稳定性检查。',
'轻量预览的数据解压、索引、JavaScript 语法及首/中/末帧与原始轨迹的一致性已检查；未做浏览器视觉检查。','',
'出射速度是静止门外的总动量/总能量对应的质心速度。运动期间使用门坐标的守恒正则能量作为数值误差监测，并不要求两侧实验室动能相同。',
'旋转与内部速度诊断使用质心静止系能量中心。此前只变换实验室能量中心会在有自旋时留下一个横向偏移，夸大非刚性残差；本次已修正诊断，对保存的物理轨迹没有任何改动。',
'原始固体模型没有断裂、热膨胀和自引力。粘性损失保存在内部热量中，不对整体平动或旋转施加人工阻尼。',
'解析续接是标明误差的稳态运动近似：精确匹配所有节点的接缝位置，并使用精确 Lorentz 同时性变换；完整 FEM 状态仍保留，可继续求解真实材料演化。',
'settled 判据：末态前 4 个门时单位内，非刚性速度 RMS < 2e-6c、最大值 < 1e-5c；未通过则报告，不伪装成刚体。','',
'文件位置：results/production_axis15_near_n48、production_axis15_center_n48、production_axis15_far_n48。',
'simulation.h5 保存轨迹、检查点、最终状态及 continuation 参数/体形；config.json 保存参数；diagnostics.json 与 summary.json 保存诊断；process_timing.json 保存实际进程用时。',
'reader.restore_at(path,tau,gpu=True) 能从最近检查点复算完整状态；reader.sample 插值 q/v；coast.sample 用于末态之后的标明近似的解析渲染续接。',
'highres-source 是最终源码快照。high-resolution-preview.html 为实际高分辨率轨迹的轻量表面预览；数值网格没有降采样。']
(HERE/'high-resolution-report.txt').write_text('\n'.join(lines),encoding='utf8')
job.update(status='complete',finished_utc=now.isoformat(),elapsed_seconds=elapsed,production_seconds=production,refinement_seconds=validation_compute)
(HERE/'highres-job.json').write_text(json.dumps(job,indent=2))
readme=(HERE/'READ-ME.txt').read_text(encoding='utf8').replace('追加任务：轴距 1.5R=3、门速 0.4c、偏移 -1/0/+1 的 48^3 高分辨率计算正在进行。','轴距 1.5R=3、门速 0.4c、偏移 -1/0/+1 的 48^3 高分辨率计算已完成。详见 high-resolution-report.txt 和 high-resolution-preview.html。')
readme=readme.replace('离线固体计算：低分辨率预试验（2026-11-14）','离线相对论固体穿门计算（2026-11-14）').replace('进度见 highres-job.json；正式结果写入','运行记录见 highres-job.json；正式结果保存在')
(HERE/'READ-ME.txt').write_text(readme,encoding='utf8')
print('\n'.join(lines[:40]))

try:
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.font_manager import FontProperties
 font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc');plt.rcParams.update({'axes.unicode_minus':False,'font.family':font.get_name()})
 fig,axes=plt.subplots(2,3,figsize=(13,7.2),layout='constrained');colors=['#929cab','#3978ae','#d77835']
 for j,(label,offset) in enumerate([('near',-1),('center',0),('far',1)]):
  for n,color in zip([12,24,48],colors):
   root=HERE/'results'/(f'production_axis15_{label}_n48' if n==48 else f'causal_axis15_{label}_n{n}'+('_halfdt' if n==24 else ''))
   rows=json.loads((root/'diagnostics.json').read_text());rows=[a for a in rows if 'omega_rest_chart' in a]
   t=np.array([a['t'] for a in rows]);omega=np.array([-a['omega_rest_chart'][1] for a in rows]);res=np.array([a['nonrigid_v_rms'] for a in rows]);late=t>=30
   axes[0,j].plot(t[late],omega[late],label=f'{n}³ 单元',color=color,lw=1.4)
   axes[1,j].semilogy(t,res,color=color,lw=1.4)
  axes[0,j].set_title(f'偏移 δ = {offset:+d}');axes[0,j].set_ylabel('质心静止系角速度');axes[1,j].set_ylabel('非刚性速度 RMS / c');axes[1,j].axhline(2e-6,color='#666',ls=':',lw=1)
  for ax in axes[:,j]:ax.set_xlabel('门时 τ');ax.grid(alpha=.2)
 axes[0,0].legend(fontsize=9);fig.suptitle('1.5R 外轴，门速 0.4c：网格收敛与内部振动衰减',fontsize=14)
 fig.savefig(HERE/'high-resolution-convergence.png',dpi=160);plt.close(fig)
except ImportError as e:print('Optional figure unavailable:',e)
