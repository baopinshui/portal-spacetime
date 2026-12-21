"""Record tensile and compressive extrema, their material locations, and refinement."""
import argparse
import json
from pathlib import Path
import h5py
import numpy as np
from storage import save_json


def extremes(folder,hard,windows=()):
    with h5py.File(folder/"simulation.h5") as f:
        if not f.attrs["complete"]:raise ValueError(folder)
        summary=json.loads(f.attrs["summary_json"])
        if hard:
            data=f["stress_Pa_xx_zz_xz"]
            coords=f["stress_points_xz"][:]
        else:
            data=f["stress_"+summary["stress_unit"]]
            coords=f["reference"][:][f["tetrahedra"][:]].mean(axis=1)
        ts=f["t"][:]
        results={}
        window_peaks={(a,b):0. for a,b in windows if a>=ts[0]-1e-10 and b<=ts[-1]+1e-10}
        for first in range(0,len(ts),12):
            s=data[first:first+12]
            if hard:
                mean=(s[...,0]+s[...,1])/2
                delta=np.hypot((s[...,0]-s[...,1])/2,s[...,2])
                lo=np.minimum(mean-delta,0);hi=np.maximum(mean+delta,0)
            else:
                sym=s[...,[[0,3,4],[3,1,5],[4,5,2]]]
                eigen=np.linalg.eigvalsh(sym);lo=eigen[...,0];hi=eigen[...,2]
            if window_peaks:
                samples=ts[first:first+len(s)]
                absolute=np.maximum(-lo.min(axis=1),hi.max(axis=1))
                for a,b in window_peaks:
                    mask=(samples>=a-1e-10)&(samples<=b+1e-10)
                    if mask.any():window_peaks[a,b]=max(window_peaks[a,b],float(absolute[mask].max()))
            for key,values in [("tension",hi),("compression",-lo)]:
                i,j=np.unravel_index(values.argmax(),values.shape)
                m=float(values[i,j])
                if key not in results or m>abs(results[key]["signed"]):
                    results[key]=dict(signed=m if key=="tension" else -m,
                                      t=float(ts[first+i]),material_position_m=coords[j].tolist(),sample_index=int(j))
        if hard:
            # Exact reconstructed linear displacement at each free corner at
            # the stored times; its interior is separated from the last corner
            # by the monotone rigid normal map plus O(1e-8) gradients.
            import hard as h
            corners=np.array([[-h.H,-h.H],[-h.H,h.H],[h.H,-h.H],[h.H,h.H]])
            B=h.elastic.shapes(corners,summary["polynomial_order"])
            modes=f["eigenvectors"][:]
            bx=B@modes[:B.shape[1]]; bz=B@modes[B.shape[1]:]
            ys=f["rigid_state"][:]
            seen=False
            for first in range(0,len(ts),240):
                y=ys[first:first+240]
                st=f["elastic_state"][first:first+240,:,0]
                dx=st@bx.T;dz=st@bz.T
                s=y[:,1,None]-np.sin(y[:,4,None])*(corners[:,0]+dx)-np.cos(y[:,4,None])*(corners[:,1]+dz)
                if not seen and np.any(s.max(axis=1)<0):
                    results["first_all_corners_exited"]=float(ts[first+np.flatnonzero(s.max(axis=1)<0)[0]])
                    seen=True
            assert seen and np.all(s[-1]<0)
        results["summary"]=summary
        if windows:results["common_window_peak"]={f"{a:g}..{b:g}":v for (a,b),v in window_peaks.items()}
        return results


def report(root):
    specs=dict(rel="rel",soft="soft",hard="hard",rel_n16="verification/rel_n16",
               soft_n16="verification/soft_n16",hard_refined="verification/hard_refined")
    results={k:extremes(root/path,k.startswith("hard")) for k,path in specs.items()}
    for key in ["rel_refined","soft_refined","rel_time","soft_time"]:
        results[key]=json.loads((root/"verification"/key/"summary.json").read_text())
    out=dict(principal_stress=results,stress_sign="positive=tension; negative=compression",
             rel_unit="stress divided by reference density, m^2/s^2",SI_unit="Pa",
             coordinates="reference cube centered at zero; FEM (x,y,z), hard planar (x,z)",
             finite_element_sampling="one actual-side centroid per tetrahedron, stored at 60 Hz",
             hard_sampling="33x33 planar grid, 240 Hz baseline, 480 Hz refinement")
    save_json(root/"stress-comparison.json",out)
    lines=["零厚翻转门中心扫过方块","",
           "门半径 2 m，门心绕距离 3 m 的轴以 0.4 m/s 运动，静止出口。未启用断裂。三组主数据覆盖门心固有时 -6 s 至 48 s。",
           "rel、soft、hard 子目录中的 simulation.h5 是完整轨迹；verification 子目录保存穿门时段的加密计算。坐标、单位和读取方式见求解器 README.md。",
           "以下为已存帧和空间采样点的主应力极值。正值为拉应力，负值为压应力。位置为方块自身的初始材料坐标，单位 m。",""]
    for name,title in [("rel_n16","相对论组"),("soft_n16","低速软材料组"),("hard_refined","低速硬材料组")]:
        r=results[name];unit="m²/s²（应力除以参考密度）" if name.startswith("rel") else "Pa"
        lines.append(f"{title}，{unit}")
        for k,label in [("tension","拉"),("compression","压")]:
            item=r[k]
            lines.append(f"  {label}主应力 {item['signed']:.8g}，τ={item['t']:.5f} s，材料坐标 {np.array(item['material_position_m']).round(5).tolist()}")
    lines+=["","表格中的峰值受网格和帧采样影响。硬材料采用小应变黏弹性模态近似。软材料使用三维非线性黏弹性。",
            "空间加密的主应力绝对峰值（8、12、16 个单元边分段，每个立方体分为 6 个四面体）"]
    for key in ["rel","soft"]:
        peaks=[results[key]["summary"]["peak_abs_principal_stress"],results[key+"_refined"]["peak_abs_principal_stress"],
               results[key+"_n16"]["summary"]["peak_abs_principal_stress"]]
        lines.append(f"  {key}    "+"    ".join(f"{v:.8g}" for v in peaks))
    lines+=["","physics-checks.json 记录界面切割、由有限厚度趋零的载荷和质点检验，以及完整轨迹的穿越计数和硬材料整体能量漂移。"]
    (root/"结果说明.txt").write_text("\n".join(lines)+"\n",encoding="utf-8-sig")


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path)
    report(p.parse_args().data)
