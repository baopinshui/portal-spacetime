import pathlib,json,math
HERE=pathlib.Path(__file__).resolve().parent
r=json.loads((HERE/'complete-report.json').read_text())
lines=['新增连续介质计算：三组滚转门与一组偏心翻转门','',
'几何：R=2 m，a=0.3 m，h=0.12 m；初始固有半边长 0.44 m；preserve 拼接，twist=0。',
'滚转三组：门中心不动，入口门绕法向以 0.25 rad/s 滚转（半径 R 处线速度 0.5 m/s）；方块以 0.5 m/s 正中入射；另一端静止。',
'时间零点取初始匀速入射轨迹外推到入口门中心平面的时刻，滚转相位也在该时刻为零；实际物质进入门后按方程演化。',
'翻转新增组：c=1 m/s，转轴到门中心距离 R=2 m，门中心线速度 0.4 m/s，方块相对正中入射向远离转轴方向偏移 1 m；方块原先在外部实验室静止。',
'两类运动都使用当前等固有时、无平动位移记忆的门；只计算穿越正面的区域，逐帧检查物质没有进入门框区域。','',
'材料：沿用已有因果超弹性 + Maxwell 松弛模型，lambda=0，松弛时间 0.4 s。',
'相对论数值：rho0 归一化为 1，mu/rho0=0.18，mu_v/rho0=0.10；c=1。',
'SI 软材料：c=299792458 m/s，rho0=1000 kg/m³，mu=180 Pa，mu_v=100 Pa。',
'SI 硬材料：同样的 c、rho0，mu=4.5 GPa，mu_v=2.5 GPa。','',
'SI 软材料保留完整非线性材料，运动方程使用经过无消减有限 c 实现核对的解析牛顿极限；保留门内 shift 及其空间导数引起的作用。这里速度/光速平方约 10^-17。这样避免用两个约 c² 的大数相减提取小动能。','',
'滚转门内的面区度规：ds²=-c²dτ²+|dq+β(q)dτ|²，β=(Ω f(s)y,-Ω f(s)x,0)。',
'L=πh/2，f(s)=smoothstep5((s+L)/(2L))，并在门外截为 0 或 1。滚转入口中心静止，因此 τ 与外部实验室时间一致。',
'该度规不显含 τ，也具有绕轴对称性；因此无外加力矩的介质总规范角动量 Lz 守恒。开始时 Lz=0，滚转组可以发生扭曲和扭转波，但最终不能凭空保留整体轴向自转。','',
'正式结果与实际用时（墙钟；同机浏览器等程序以及部分精度复核共享 GPU，不能视作独占 GPU 性能测试）：']
names={'rel_roll':'相对论滚转','si_soft_roll':'SI 软材料滚转','rel_flip_edge_far':'相对论边框轴、向外偏移 1 的翻转'}
for key,name in names.items():
    a=r[key];s=a['summary'];speed=math.sqrt(sum(v*v for v in s['center_velocity']));omega=s['omega_rest_chart'];validation=a['validation']
    lines.extend(['',name,f"  状态文件：{a['path']}",f"  网格：{s['nodes']} 节点、{s['elements']} 三线性六面体、{s['quadrature_points']} 积分点，float64；不是八点方块。",f"  结束 τ={s['t']:.8g} s；计算用时 {s['wall_seconds']:.2f} s（{s['wall_seconds']/60:.2f} min）。",f"  出射整体速度 {speed:.10g} m/s；共动系拟合角速度（门内统一坐标）{omega} rad/s。",f"  剩余非刚性速度 RMS={s['nonrigid_v_rms']:.6g}、最大值={s['nonrigid_v_max']:.6g} m/s。",f"  全程最大相对能量漂移 {s['max_energy_relative_error']:.6g}；主伸长范围约 {s['peak_min_stretch']:.6g} — {s['peak_max_stretch']:.6g}。",f"  门框最小余量 {validation['rim_clearance_min']:.6g} m；全部保存帧数值有限。",f"  n=24 与 n=48 在穿越段的位置 RMS 最大差异 {a['space_refinement']['position_rms_max']:.6g} m。",f"  n=24 时间步减半的位置 RMS 最大差异 {a['time_refinement']['position_rms_max']:.6g} m。"])
    if key!='rel_flip_edge_far':
        lines.append(f"  轴向总角动量最大数值漂移 {a['max_axial_angular_momentum_drift']:.6g}（归一化参考密度）。")
        lines.append(f"  相对零滚转拼接的最终取向角约 {a['final_orientation_angle_degrees']:.7g} 度；这是有限角度变化，不是持续角速度。")
    bulk=a['bulk_space_refinement']
    lines.append(f"  n=24→48 的晚期整体速度向量差 {bulk['velocity_vector_difference']:.6g} m/s，共动系自旋角动量向量差 {bulk['rest_spin_vector_difference']:.6g}；两组末时刻及残余振动不同。")
    if key=='rel_flip_edge_far':
        lines.append(f"  n=24→48 的晚期拟合角速度大小差约 {100*bulk['fitted_angular_speed_relative_difference']:.4g}%。出射世界坐标的旋转方向是 +Y，统一坐标的 -Y。")
    lines.append(f"  自动终止判据：RMS<{s['settled_criterion']['velocity_rms']:g} 且点最大值<{s['settled_criterion']['velocity_point_max']:g} m/s，持续 4 s；本次是否达到：{s['settled']}。")
h=r['si_hard_roll']['summary'];audit=h['audit']
lines.extend(['','SI 硬材料滚转',f"  状态文件：{r['si_hard_roll']['path']}",f"  三维 16 阶 Legendre Ritz，{h['elastic_modes']} 个受激对称扇区中的弹性模态；自然自由表面边界条件。",'  精确推进分段线性载荷下的模态声学振动及 Maxwell 内变量；刚体主运动由守恒能量消去速度，再补入形变对整体运动的一阶反馈。',f"  正式计算 {h['wall_seconds']:.2f} s；最后一轮场量/反馈/收敛核对 {audit['wall_seconds']:.2f} s。",f"  最终出射速度 {h['final_center_speed_corrected']:.16g} m/s；领先阶最终整体角速度精确为 0。",f"  比耗散热 {h['final_heat_specific']:.8g} J/kg；最终弹性速度 RMS {h['final_elastic_velocity_rms']:.5g} m/s。",f"  最高采样主应力 {audit['sampled_peak_principal_stress_Pa']:.7g} Pa；最大采样主应变 {audit['sampled_peak_principal_strain']:.7g}；最大采样位移 {audit['sampled_peak_displacement_m']:.7g} m。",f"  12→16 阶位移 RMS 最大差异 {audit['p12_vs_p16']['displacement_rms_max']:.6g} m；时间步减半检查 {audit['dt240_vs_dt480']['displacement_rms_max']:.6g} m。",f"  耗散热反推出射速度与反馈积分的差 {h['heat_speed_loss_check']:.6g} m/s。",f"  小应变分裂中忽略的外场/转动耦合加速度残差，采样最大值约 {audit['neglected_external_acceleration_residual_m_s2']:.6g} m/s²。",'  此组是有收敛与残差检查的小应变近似，并非完整非线性 FEM；SI 软材料与两个 c=1 场景使用完整非线性 FEM。','',
'误差口径：这些差值为实际网格/步长/模态阶数复核得到的误差指标，不是严格的全时空误差上界。高分辨率仍是有限分辨率；不把输出的全部小数位当作已证明的有效数字。','',
'状态恢复：',
'  rel/reader.py 和 soft/reader.py：restore(path) 恢复完整末态；restore_at(path,τ) 从前一检查点重放，恢复 q、v、Maxwell 张量 Z 和热变量。sample(path,τ) 只做渲染所需的轨迹插值。',
'  hard_reader.py：state_at(path,τ) 恢复模态位置、速度、Maxwell 幅值、热量与整体位形；reconstruct(state,A,gradients=True) 可在任意材料坐标 A 上恢复位置、速度、应变和应力。',
'  flip-source/reader.py 与固化的原求解器源码可恢复新增翻转组；HDF5 已附参考材料坐标、节点权重、单元连接和状态布局。',
'  HDF5 的 q 是门的统一坐标。门内没有唯一的外部欧氏三维位置，不能把 q 直接冒充外部实验室坐标。滚转门外可用 world_events 映射；翻转门外的事件还必须考虑两边的时间映射。',
'  完整状态恢复、重启与测试段重放见 verify_reader_*.json；CPU/GPU 比较见 rel/verification.json、soft/verification.json。','',
'  各 FEM reader 应在相应源码目录运行或在独立 Python 进程导入，避免同名 solid/gpu 模块互相覆盖。','',
'验证图：validation.png；硬材料应力、形变与耗散曲线：hard-fields.png。详尽机器可读结果：complete-report.json。源码校验：source-sha256.json。',
'没有修改 v3.3、v4 或先前保留的正中入射结果；新计算均另存。'])
(HERE/'REPORT.txt').write_text('\n'.join(lines),encoding='utf-8')
print(HERE/'REPORT.txt')
