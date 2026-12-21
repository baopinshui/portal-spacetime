"""Audit the zero-thickness counterpart of rel_flip_edge_far against its archived run."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import numpy as np


def exit_motion(h):
    # All vertices are in the flat exit. Evaluate the same material four-
    # momentum at the four quadrature vertices of each reference tetrahedron.
    nodes=h["q_v"][-1]
    assert nodes[:,2].max()<0
    cells=h["tetrahedra"][:]
    q,v=nodes[:,:3],nodes[:,3:]
    V=v[cells]
    F=q[cells].transpose(0,2,1)@h["shape_gradients"][:]
    D=abs(np.linalg.det(F))[:,None]
    state=h[f"checkpoints/{len(h['t'])-1}"][:]
    Z=state[:,:,:9].reshape(*state.shape[:2],3,3)
    Jz=np.sqrt(np.linalg.det(Z))
    mu,mv=.18,.10
    G=F[:,None]@(mu*np.eye(3)+mv*Jz[:,:,None,None]*np.linalg.inv(Z))@F.transpose(0,2,1)[:,None]
    tr=np.trace(G,axis1=2,axis2=3)
    Gv=(G@V[...,None])[...,0]
    l=np.sqrt(1-(V*V).sum(axis=2))
    J=D/l
    p=((1+state[:,:,9]-2*(mu+mv))/l)[...,None]*V+(tr[...,None]*V-Gv)/D[...,None]
    stored=state[:,:,9]+.5*((tr+(Gv*V).sum(axis=2)/l**2)/J+(mu+mv/Jz)*J-4*(mu+mv))
    energy=(p*V).sum(axis=2)+(1+stored)*l
    assert abs(energy.mean()-(1+h["canonical_energy_specific"][-1]))<1e-11
    # Reuse the old archive's rest-frame spin fit, including the centroid shift.
    source=Path(__file__).resolve().parents[1]/"rebuild-11/rel/solid.py"
    spec=importlib.util.spec_from_file_location("finite_archive_solid",source)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    weight=.88**3/cells.size
    E=float(energy.sum()*weight);P=p.sum(axis=(0,1))*weight
    C=(q[cells]*energy[...,None]).sum(axis=(0,1))*weight/E
    L=np.cross(q[cells],p).sum(axis=(0,1))*weight
    return m.rotation_stats(q,v,np.bincount(cells.ravel())*weight,E,P,C,L)


def crossing_history(h,stride=1,end=None):
    all_times=h["t"][:]
    stop=None if end is None else int(np.searchsorted(all_times,end+1e-12,side="right"))
    frames=slice(0,stop,stride)
    s=h["q_v"][frames,:,2]
    ts=all_times[frames];ref=h["reference"][:]
    pos=s>0
    assert np.all(pos[0]) and np.all(s[-1]<0)
    down=pos[:-1]&~pos[1:];up=~pos[:-1]&pos[1:]
    def time_at_plane(i,node):
        return float(ts[i]+(ts[i+1]-ts[i])*s[i,node]/(s[i,node]-s[i+1,node]))
    events=[]
    for i,node in zip(*np.nonzero(up)):
        before=int(np.flatnonzero(down[:i,node])[-1])
        after=int(i+1+np.flatnonzero(down[i+1:,node])[0])
        events.append(dict(node=int(node),reference_xyz=ref[node].tolist(),
                           earlier_outbound=time_at_plane(before,node),return_to_entrance=time_at_plane(i,node),
                           next_outbound=time_at_plane(after,node),
                           max_return_depth_m=float(s[i+1:after+1,node].max()),
                           earlier_exit_depth_m=float(-s[before+1:i+1,node].min())))
    assert np.all(down.sum(axis=0)==up.sum(axis=0)+1)
    return dict(nodes=len(ref),first_entry_sample_s=float(ts[np.flatnonzero(down.any(axis=1))[0]+1]),
                returning_nodes=int(up.any(axis=0).sum()),return_events=len(events),
                last_exit_sample_s=float(ts[np.flatnonzero(np.any(s>=0,axis=1))[-1]+1]),
                max_return_depth_m=max((e["max_return_depth_m"] for e in events),default=0.),
                events=events)


def archive_samples(field,ref,n):
    # Trilinear interpolation also handles a refinement that does not divide
    # the archive's 48 cells per side. The pre-contact placement is affine.
    u=(ref/.88+.5)*n
    lo=np.minimum(np.floor(u).astype(int),n-1)
    fraction=u-lo
    result=np.zeros_like(ref)
    for x,y,z in np.ndindex(2,2,2):
        corner=np.array([x,y,z])
        index=(lo+corner)@np.array([1,n+1,(n+1)**2])
        weights=np.where(corner,fraction,1-fraction).prod(axis=1)
        result+=weights[:,None]*field[index]
    return result


def archive_event(archive,diagnostics,component,level):
    i=next(i for i,row in enumerate(diagnostics) if row[component]<level)
    assert i>0 and all(row[component]<level for row in diagnostics[i:])
    times=archive["trajectory/tau"][:]
    lo=int(np.argmin(abs(times-diagnostics[i-1]["t"])))
    hi=int(np.argmin(abs(times-diagnostics[i]["t"])))
    for frame in range(lo+1,hi+1):
        s=archive["trajectory/q"][frame,:,2]
        if (s.min() if component=="min_s" else s.max())<level:
            return float(times[frame])
    raise ValueError("Finite-thickness event was not in its diagnostics bracket")


def report(root,old):
    import h5py
    from report import extremes
    from storage import save_json
    runs={"n8":root/"rel_flip_edge_far",**{key:root/"verification"/key for key in ("n12","n16","n16_time","n20")}}
    results={}
    with h5py.File(old/"simulation.h5") as archive:
        cfg=json.loads(archive.attrs["config_json"])
        old_summary=json.loads((old/"summary.json").read_text())
        diagnostics=json.loads((old/"diagnostics.json").read_text())
        half=cfg["geometry"]["L"]
        finite_entry=archive_event(archive,diagnostics,"min_s",half)
        finite_exit=archive_event(archive,diagnostics,"max_s",-half)
        assert cfg["id"]=="rel_flip_edge_far" and cfg["physical_c"]==1
        params=cfg["parameters"]; ar=archive["reference"][:]
        for key,folder in runs.items():
            with h5py.File(folder/"simulation.h5") as h:
                meta=json.loads(h.attrs["config_json"])
                assert (meta["axis_distance_m"],meta["center_offset_m"],meta["mouth_speed_m_s"])==(params["radius"],params["offset"],params["speed"])
                assert meta["mu_specific"]==params["params"]["mu"] and meta["maxwell_shear_modulus_specific"]==params["params"]["muv"]
                assert meta["thickness_m"]==0 and not meta["fracture"] and meta["relax_s"]==params["params"]["relax"]
                ref=h["reference"][:];old_n=cfg["n"]
                assert np.max(abs(archive_samples(ar,ref,old_n)-ref))<1e-13
                k=int(np.argmin(abs(archive["trajectory/tau"][:]-h["t"][0])))
                assert abs(archive["trajectory/tau"][k]-h["t"][0])<1e-12
                q0=archive_samples(archive["trajectory/q"][k],ref,old_n)
                v0=archive_samples(archive["trajectory/v"][k],ref,old_n)
                assert q0[:,2].min()>cfg["geometry"]["L"]
                qerr=float(abs(q0-h["q_v"][0,:,:3]).max());verr=float(abs(v0-h["q_v"][0,:,3:]).max())
                assert qerr<1e-7 and verr<1e-7,(key,qerr,verr)
                motion=exit_motion(h)
                crossings=crossing_history(h)
                if key=="n16_time":
                    common_frames=crossing_history(h,stride=2,end=results["n16"]["summary"]["end"])
            results[key]=dict(**extremes(folder,False,windows=[(-2,3),(-2,3.5),(-2,5)]),crossings=crossings,
                              initial_q_max_error_m=qerr,initial_v_max_error_m_s=verr,
                              exit_motion=motion)
    fine=results["n20"];main=results["n8"]
    original={ev["node"] for ev in results["n16"]["crossings"]["events"]}
    refined={ev["node"] for ev in results["n16_time"]["crossings"]["events"]}
    sampled={ev["node"] for ev in common_frames["events"]}
    time_check=dict(original_count=len(original),half_step_count=len(refined),half_step_at_60Hz_count=len(sampled),
                    shared_at_60Hz=len(original&sampled),shared_with_all_120Hz_samples=len(original&refined))
    result=dict(scene=cfg["id"],geometry=dict(radius_m=2,axis_distance_m=2,radial_offset_m=1,
                center_speed_m_s=.4,c_m_s=1,thickness_m=0,fracture=False),
                finite_thickness_source=str(old),finite_thickness=dict(half_thickness_m=cfg["geometry"]["L"],
                mesh=cfg["n"],end=old_summary["t"],first_entry_sample_s=finite_entry,
                first_all_exited_sample_s=finite_exit,center_velocity=old_summary["center_velocity"],
                omega_rest_chart=old_summary["omega_rest_chart"],peak_stretches=[old_summary["peak_min_stretch"],old_summary["peak_max_stretch"]]),
                zero_thickness=results,return_time_refinement=time_check)
    save_json(root/"偏心扫过结果.json",result)
    lines=["零厚非惯性门偏心扫过相对论材料方块","",
           "入口转轴经过门框，距门心 2 m。初始静止的 0.88 m 方块相对门心向外偏移 1 m。门心速度 0.4 m/s，出口静止，c=1 m/s。未启用断裂。",
           "主轨迹在 rel_flip_edge_far/simulation.h5，从 τ=−6 到 48 s，60 Hz。verification 下 n12、n16、n20 为空间加密，n16_time 以一半时间步和两倍采样率重复 n16。应力单位为应力除以参考密度，m²/s²。","",
           "细网格的采样结果"]
    for key,label in [("tension","峰值拉主应力"),("compression","峰值压主应力")]:
        p=fine[key]
        lines.append(f"{label} {p['signed']:.6g}，τ={p['t']:.4f} s，方块初始材料坐标 {np.round(p['material_position_m'],5).tolist()} m。")
    lines.extend([f"首次全部出门的采样时刻 {fine['summary']['first_all_nodes_exited']:.4f} s，界面截面与门框的最小采样间隙 {fine['summary']['rim_clearance_m']:.5f} m。",
                  "同取 −2 至 3 s，每边 8、12、16、20 段网格的主应力绝对峰值分别为 "+"、".join(f"{results[k]['common_window_peak']['-2..3']:.6g}" for k in ("n8","n12","n16","n20"))+"。应力取四面体质心，局部峰值受空间分辨率影响。",
                  "逐节点穿越统计（从出口侧短暂回到入口侧，再次出门）"])
    for name,r in results.items():
        c=r["crossings"]
        lines.append(f"  {name}    {c['returning_nodes']} / {c['nodes']} 个节点有回穿，回到入口侧的最深采样距离 {c['max_return_depth_m']:.5g} m；最后一次全体出门在 τ={c['last_exit_sample_s']:.4f} s。")
    lines.append(f"同取 60 Hz 帧比较，16 格原时间步和半时间步分别检出 {len(original)}、{len(sampled)} 个回穿节点，两者共有 {len(original&sampled)} 个相同材料节点。")
    half_peak=results["n16_time"]["common_window_peak"]["-2..3.5"]
    fine_peak=fine["common_window_peak"]["-2..3.5"]
    lines.append(f"同取 −2 至 3.5 s，16 格半步与 20 格的主应力绝对峰值为 {half_peak:.5g}、{fine_peak:.5g} m²/s²，相差 {100*(fine_peak/half_peak-1):.1f}%。出门后局部压应力峰值仍有明显的离散误差。")
    if original and fine["crossings"]["returning_nodes"]==0:
        lines.append("16 格观察到的短暂回穿在 20 格未复现，其连续体极限尚未确定。")
    lines.extend([
                  "",f"相同门心时钟下，有厚度门（总厚 0.60 m）首次碰到入口、全部离开出口分别在 {finite_entry:.4f}、{finite_exit:.4f} s；零厚门每边 20 格的两次采样时刻为 {fine['crossings']['first_entry_sample_s']:.4f}、{fine['crossings']['last_exit_sample_s']:.4f} s。",
                  "", "τ=48 s 出口展开标架的能量中心速度 P/E （x、y、s，m/s）",
                  f"零厚门    {np.round(main['exit_motion']['center_velocity'],7).tolist()}",
                  f"有厚度门  {np.round(old_summary['center_velocity'],7).tolist()}",
                  "零厚门与有厚度门使用不同的空间离散。零厚门的逐网格结果、能量漂移和穿门计数均列在同目录 JSON。"])
    (root/"结果说明.txt").write_text("\n".join(lines)+"\n",encoding="utf-8-sig")


def plot_data(root):
    import h5py
    stats=json.loads((root/"偏心扫过结果.json").read_text(encoding="utf8"))["zero_thickness"]["n20"]
    panels=[]
    with h5py.File(root/"verification/n20/simulation.h5") as h:
        ref=h["reference"][:][h["tetrahedra"][:]].mean(axis=1)
        n=stats["summary"]["n"]
        bins=np.floor((ref[:,[0,2]]+.44)*n/.88).astype(int)
        for key in ("tension","compression"):
            peak=stats[key]
            i=int(np.argmin(abs(h["t"][:]-peak["t"])))
            s=h["stress_m2_s2"][i]
            eigen=np.linalg.eigvalsh(s[:,[[0,3,4],[3,1,5],[4,5,2]]])
            grid=np.zeros((n,n))
            np.maximum.at(grid,(bins[:,1],bins[:,0]),eigen[:,-1] if key=="tension" else -eigen[:,0])
            assert np.isclose(grid.max(),abs(peak["signed"]))
            panels.append(dict(**peak,grid=grid.tolist()))
    return panels


def draw(root,panels):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.font_manager import FontProperties
    plt.rcParams.update({"font.family":FontProperties(fname="C:/Windows/Fonts/msyh.ttc").get_name(),"axes.unicode_minus":False})
    fig,axes=plt.subplots(1,2,figsize=(8.6,4.7))
    for ax,panel,title in zip(axes,panels,["拉伸","压缩"]):
        im=ax.imshow(panel["grid"],origin="lower",extent=[-.44,.44,-.44,.44],
                     vmin=0,interpolation="nearest",cmap="magma")
        x,_,z=panel["material_position_m"]
        ax.plot(x,z,"o",mfc="none",mec="cyan",ms=8,mew=1.4)
        ax.set(xlim=(-.44,.44),ylim=(-.44,.44),xticks=[-.44,0,.44],yticks=[-.44,0,.44],
               xlabel="材料 x（m，向右远离转轴）",ylabel="材料 z（m）",
               title=f"{title}    {panel['signed']:+.3f} m²/s²    τ = {panel['t']:.3f} s")
        fig.colorbar(im,ax=ax,fraction=.046,pad=.035)
    fig.suptitle("零厚翻转门扫过向外偏移 1 米的方块",fontsize=16)
    fig.subplots_adjust(left=.09,right=.925,top=.8,bottom=.20,wspace=.46)
    fig.text(.08,.045,"每图取对应主应力达到极值的存储帧。颜色为沿 y 取最大值的应力绝对值除以参考密度，青圈标记峰值。",fontsize=8.5)
    fig.savefig(root/"应力峰值位置.png",dpi=165,facecolor="white")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--archive",type=Path,default=Path("E:/传送门计算结果/rebuild-11/highres/production/rel_flip_edge_far"))
    p.add_argument("--plotter",type=Path)
    p.add_argument("--draw",action="store_true")
    a=p.parse_args()
    if a.draw:draw(a.data,json.load(sys.stdin))
    else:
        report(a.data,a.archive)
        if a.plotter:
            subprocess.run([str(a.plotter),__file__,str(a.data),"--draw"],input=json.dumps(plot_data(a.data)),text=True,check=True)
