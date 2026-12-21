"""Intrinsic outgoing spins of eight initial material octants; no new trajectories."""
import json,pathlib,time
import mpmath as mp
from compute import constants,entry,evaluate,coefficients
mp.mp.dps=40
HERE=pathlib.Path(__file__).resolve().parent
T=mp.mpf(4)

def integrate(coeff,case,sx,sz,n,gauss):
    eps,v,g,L=constants(case)
    if gauss:
        node,w=mp.gauss_quadrature(n,'legendre')
        a=[mp.mpf('.22')*(node[i]+1) for i in range(n)]
        ws=[w[i]/2 for i in range(n)]
    else:
        a=[mp.mpf('.44')*i/n for i in range(n+1)]
        ws=[mp.mpf('.5')/n if i in (0,n) else mp.mpf(1)/n for i in range(n+1)]
    mean=mp.matrix([0,0,0,0]);cross=mp.mpf(0);latest=-mp.inf
    for i,xx in enumerate(a):
        for j,zz in enumerate(a):
            x0,te=entry(sx*xx,sz*zz,g)
            x,px,ps,elapsed=evaluate(coeff,x0);texit=te+elapsed;latest=max(latest,texit)
            dt=T-texit;qx=x+px/g*dt;qs=-L+ps/g*dt;weight=ws[i]*ws[j]
            mean+=weight*mp.matrix([qx,qs,px,ps]);cross+=weight*(qx*ps-qs*px)
    assert latest<T
    intrinsic=cross-(mean[0]*mean[3]-mean[1]*mean[2])
    boost=1/mp.sqrt(1-eps*(mean[2]**2+mean[3]**2)/g**2)
    return dict(L_lab_per_octant_mass=str(intrinsic),L_own_com_per_octant_mass=str(boost*intrinsic),mean_q_intrinsic=[str(mean[0]),str(mean[1])],mean_p_intrinsic=[str(mean[2]),str(mean[3])],mean_velocity_world=[str(mean[2]/g),'0',str(-mean[3]/g)],latest_exit_tau=str(latest))

def decomposition(blocks,case):
    eps,v,g,L=constants(case)
    q=[mp.fsum(mp.mpf(b['mean_q_intrinsic'][i]) for b in blocks)/4 for i in range(2)]
    p=[mp.fsum(mp.mpf(b['mean_p_intrinsic'][i]) for b in blocks)/4 for i in range(2)]
    internal=mp.fsum(mp.mpf(b['L_lab_per_octant_mass']) for b in blocks)/4
    orbital=mp.fsum((mp.mpf(b['mean_q_intrinsic'][0])-q[0])*(mp.mpf(b['mean_p_intrinsic'][1])-p[1])-(mp.mpf(b['mean_q_intrinsic'][1])-q[1])*(mp.mpf(b['mean_p_intrinsic'][0])-p[0]) for b in blocks)/4
    boost=1/mp.sqrt(1-eps*mp.fsum(a*a for a in p)/g**2)
    return dict(internal_sum_lab_per_total_mass=str(internal),orbital_sum_lab_per_total_mass=str(orbital),total_lab_per_total_mass=str(internal+orbital),total_com_per_total_mass=str(boost*(internal+orbital)))

def main():
    start=time.perf_counter();out={}
    for case in ['relativistic_center','si_center']:
        coeff=[[mp.mpf(x) for x in row] for row in json.loads((HERE/case/'transfer_coefficients.json').read_text())['coefficients']]
        half=coefficients([[mp.mpf(v) for v in json.loads((HERE/case/f'node_{j:02d}.json').read_text())['final']] for j in range(0,33,2)])
        rows=[]
        for sx,sz in [(-1,-1),(-1,1),(1,-1),(1,1)]:
            fixed=integrate(coeff,case,sx,sz,64,False)
            g16=integrate(coeff,case,sx,sz,16,True);g24=integrate(coeff,case,sx,sz,24,True)
            h24=integrate(half,case,sx,sz,24,True)
            row=dict(X_sign=sx,Z_sign=sz,Y_signs=[-1,1],initial_octant_center_XZ=[sx*.22,sz*.22],original_grid=fixed,continuous=g24,quadrature16_vs24_abs_difference=str(abs(mp.mpf(g16['L_own_com_per_octant_mass'])-mp.mpf(g24['L_own_com_per_octant_mass']))),transfer_degree16_vs32_abs_difference=str(abs(mp.mpf(h24['L_own_com_per_octant_mass'])-mp.mpf(g24['L_own_com_per_octant_mass']))))
            rows.append(row)
            print(case,sx,sz,fixed['L_own_com_per_octant_mass'],flush=True)
        out[case]=dict(quadrants_each_repeated_at_Y_signs=rows,original_grid_decomposition=decomposition([r['original_grid'] for r in rows],case),continuous_decomposition=decomposition([r['continuous'] for r in rows],case))
        reference=json.loads((HERE/case/'summary.json').read_text())
        for key,refkey in [('original_grid_decomposition','original_grid'),('continuous_decomposition','gauss24')]:
            error=abs(mp.mpf(out[case][key]['total_com_per_total_mass'])-mp.mpf(reference[refkey]['L_com_per_rest_mass']))
            out[case][key]['reconstruction_error']=str(error)
            assert error<mp.mpf('1e-27')
    out['metadata']=dict(units='m^2/s',normalization='each octant initial rest mass m_i=M0/8',spin='about each octant own center of energy in its own total-momentum rest frame; world Y component; X and Z components zero by independent uniform Y extrusion',partition='initial material cube [-0.44,0.44]^3 split at X=Y=Z=0, not post-deformation spatial bins',Y_extrusion='analytical integration only; no 3D particle dataset',original_sampling='original 129 grid split into two 65 grids per X/Z axis, shared midplane has half trapezoid weight in each part',comparison_lab_time=str(T),seconds=time.perf_counter()-start)
    (HERE/'octant-angular-momenta.json').write_text(json.dumps(out,indent=2))
    lines=['尘埃立方体八等分：出射自旋角动量','', '按初始材料坐标沿 X=Y=Z=0 切分，每块边长 0.44 m、初始静质量 m_i=M0/8。','X 正向远离翻转轴，Y 沿轴，Z 沿原初始坐标；标签随粒子运动。','表格是每块自身总动量静止系、关于自身能量质心的 L_y/m_i，单位 m²/s。L_x=L_z=0。','保持原 129×129 采样和梯形权重：分块边界的权重分摊，不重复计数。','']
    for case in ['relativistic_center','si_center']:
        lines.append(case)
        for row in out[case]['quadrants_each_repeated_at_Y_signs']:
            for sy in [-1,1]:
                lines.append(f"  (X,Y,Z)=({row['X_sign']:+d},{sy:+d},{row['Z_sign']:+d}): {mp.nstr(mp.mpf(row['original_grid']['L_own_com_per_octant_mass']),14)}")
        d=out[case]['original_grid_decomposition']
        lines.extend(['  同一个出口实验室系中的加和（每项除以整个方块初始静质量 M0）：',f"    各块内部自旋之和：{d['internal_sum_lab_per_total_mass']}",f"    各块质心相对整体质心的轨道角动量：{d['orbital_sum_lab_per_total_mass']}",f"    两项相加：{d['total_lab_per_total_mass']}",f"    再变到整体总动量静止系：{d['total_com_per_total_mass']}",f"    与此前整体结果的差：{d['reconstruction_error']}",''])
    lines.extend(['每块物理角动量 = 表值 × 该块初始静质量；若整个方块总静质量为 1 kg，则表值除以 8 得到 kg·m²/s。','各块自身静止系不同，不能直接把表值相加当成整个方块的自旋；必须在共同参考系加上质心轨道项。','使用已验证的 40 位高精度传递函数，不需重新积分世界线。连续均匀分布积分与16/24点空间积分、16/32阶传递函数对照均保存在 JSON。','Y 向平移对称，所以 Y 正负两块完全相同；未重新生成三维尘埃数据。'])
    (HERE/'OCTANTS.txt').write_text('\n'.join(lines),encoding='utf-8')
    print('Complete',time.perf_counter()-start,flush=True)

if __name__=='__main__':main()
