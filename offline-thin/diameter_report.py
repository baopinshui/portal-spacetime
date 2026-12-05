"""Read completed diameter runs, check balances, draw the seam and export its movie."""
import argparse
import json
from pathlib import Path
import subprocess

import h5py
import numpy as np


def summarize(f):
    t=f["diagnostic_time"][:]; b=f["balance"][:]; peaks=f["peak"][:]
    i=int(np.argmax(abs(peaks[:,0])))
    force=b[:,2:4].copy()
    force[:,1]+=b[:,4]
    impulse=np.cumsum((force[1:]+force[:-1])*np.diff(t)[:,None]/2,axis=0)
    normal_seam_impulse=np.trapezoid(b[:,4],t)
    D=f["pure_side_profiles"][:]
    if not np.all(np.isfinite(D[1,1,-4:])):
        raise ValueError("Missing pure-side probe at t=.4, x=.25")
    balance_error=np.max(abs(b[1:,:2]-b[:1,:2]-impulse),axis=0)
    incident=1/np.sqrt(1-.4**2)-1
    return dict(mesh=json.loads(f.attrs["configuration"]),first_contact=float(f.attrs["first_contact_sample"]),
        all_out=float(f.attrs["first_all_exited_sample"]),signed_peak=float(peaks[i,0]),peak_time=float(t[i]),
        peak_material_xs=peaks[i,1:3].tolist(),peak_current_s=float(peaks[i,3]),
        interior_peak=float(peaks[:,4].max()),normal_seam_impulse=float(normal_seam_impulse),
        max_momentum_balance_error=balance_error.tolist(),
        max_energy_error_fraction_of_incident=float(np.max(abs(b[:,5]-b[0,5]))/incident),
        probe_columns=f["pure_side_profiles"].attrs["columns"].split(","),
        minus_2h=D[1,1,-3].tolist(),plus_2h=D[1,1,-2].tolist(),
        plus_minus_difference=(D[1,1,-2]-D[1,1,-3]).tolist(),
        extrapolated_difference=(2*(D[1,1,-2]-D[1,1,-3])-(D[1,1,-1]-D[1,1,-4])).tolist())


def principal(stress):
    xx,yy,ss,xs=stress.T
    mid=(xx+ss)/2;rad=np.hypot((xx-ss)/2,xs)
    return np.minimum(yy,mid-rad),np.maximum(yy,mid+rad)


def save_report(root,summary):
    (root/"接缝检查.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf8")
    fine=summary["n256_hz1920"]; base=summary["n128_hz960"];half=summary["n128_hz1920"]
    pct=lambda a,b:100*(abs(a/b)-1)
    rows=[]
    for d in summary.values():
        m=d["mesh"]
        rows.append(f'| {m["n"]} | 1/{round(1/m["dt"])} | {abs(d["signed_peak"]):.7f} | '
                    f'{d["interior_peak"]:.7f} | {d["normal_seam_impulse"]:.8f} |')
    x,ms=fine["peak_material_xs"]
    text=f"""# 中心相对论组的水平直径接缝

门的水平直径沿 x，门法向为 s，接缝位于 s=0。运动入口在 s>0，静止出口在 s<0。门速 0.4c，c=1 m/s，转轴距门心 3 m。方块以中心迎门，参考边长 0.88 m。截面采用单位参考深度的平面应变，面外运动满足 y=Y，四条面内边自由；材料保留三维本构及面外应力。未启用断裂。此模型与有自由侧面的三维方块存在不同的横向约束。

## 空间和时间加密

| 每边格数 | 积分步长（s） | 全域比主应力绝对峰值（m²/s²） | 内部峰值（m²/s²） | 法向接缝净冲量 / 总参考质量（m/s） |
|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

内部取单元参考质心到四条自由边的距离均大于 4 cm。每 1/240 s 统计一次单元质心主应力，完整场每 1/60 s 保存一次。256 格的峰值在 τ={fine['peak_time']:.5f} s，为压应力。其参考材料坐标 (X,S)=({x:.6f},{ms:.6f}) m，靠近外侧自由边，当前门坐标 s={fine['peak_current_s']:.6f} m。128 格把步长减半后，峰值变化 {pct(half['signed_peak'],base['signed_peak']):+.3f}%。在相同步长下从 128 格增加到 256 格，峰值变化 {pct(fine['signed_peak'],half['signed_peak']):+.2f}%。全域点峰的连续体极限仍待确定。

## 两侧读数与平衡

τ=0.40 s、x=0.25 m，取 s=±2h 的纯侧单元，h=0.88/256 m。入口与出口的最小比主应力分别为 {fine['plus_2h'][3]:.6f} 和 {fine['minus_2h'][3]:.6f} m²/s²，共同坐标法向速度分别为 {fine['plus_2h'][1]:.6f}c 和 {fine['minus_2h'][1]:.6f}c。各侧欧拉观测者的法向速度分别为 {fine['plus_2h'][2]:.6f}c 和 {fine['minus_2h'][2]:.6f}c。欧拉速度采用 (v+β)/N，两侧的观测标架不同。两个探针之间相隔 4h，读数差包含有限距离上的场变化。

在参考构形中取 n=∇s/|∇s|、U=−v_s/|∇s|，P=∂L/∂F、p=∂L/∂v。切向动量通量为 (Pn)_x−Up_x。同一对探针的切向动量通量之差（入口减出口）为 {fine['plus_minus_difference'][6]:.3g} m²/s²。接缝对法向的显式作用由两侧拉格朗日量之差和切割面积的导数积分。净冲量对全截面的有符号贡献求和。全时段内，比正则动量变化与体力、接缝力时间积分之间的最大差在法向为 {fine['max_momentum_balance_error'][1]:.3g} m/s，在切向为 {fine['max_momentum_balance_error'][0]:.3g} m/s。时间积分用 240 Hz 样点的梯形公式。正则能量相对于初始入射动能的最大漂移为 {fine['max_energy_error_fraction_of_incident']:.3g}。

## 数据和复核方式

每档目录的 diameter.h5 包含参考坐标与三角形连接关系、节点位置和共同坐标速度、材料轴系中的比应力 xx、yy、ss、xs 分量、三个主伸长比、动量与力的逐时统计，以及纯侧探针数据。探针字段顺序写在数据集的 columns 属性中。剖线图只用完全位于指定一侧的三角形，两侧分别绘制。动画以初始材料坐标显示拉压主应力，青线定位当时的 s=0。

三角形内按仿射 s 解析裁切，对面积分数与顶点坐标的导数直接求值。切割单元两侧计算正则动量的材料导数时，统一使用共享的内部变量变化率，包括体积因子 √det(Z) 的导数。旧三维实现中该体积因子导数先于共享变化率替换，二维程序已调整求值次序。verify_diameter.py 用独立多边形裁切和有限差分复核面积、面积导数和两侧正则动量的导数。
"""
    (root/"接缝复核.md").write_text(text,encoding="utf8")


def figure(root,paths,summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.tri import Triangulation
    plt.rcParams.update({"font.family":FontProperties(fname="C:/Windows/Fonts/msyh.ttc").get_name(),
                         "axes.unicode_minus":False,"font.size":10})
    fig,axes=plt.subplots(2,2,figsize=(11,8.2),layout="constrained")
    fine=paths[2]
    colors=["#859baa","#148386","#aa451e"]
    with h5py.File(fine) as f:
        t=f["time"][:];j=np.argmin(abs(t-.4));q=f["x_s_vx_vs"][j];tri=f["triangles"][:]
        lo,_=principal(f["stress_over_density_xx_yy_ss_xs"][j])
        ax=axes[0,0];geom=Triangulation(q[:,0],q[:,1],tri[:,[0,2,1]])
        im=ax.tripcolor(geom,facecolors=np.maximum(-lo,0),shading="flat",cmap="magma",vmin=0)
        ax.axhline(0,color="#58dfd8",lw=1.4,label="接缝  s = 0")
        ax.axvline(.25,color="white",ls=":",lw=1,label="剖线  x = 0.25 m")
        ax.set(xlabel="门坐标 x（m）",ylabel="门法向 s（m）",aspect="equal",title="τ = 0.40 s 时的局部压缩")
        ax.legend(loc="lower left",fontsize=8,framealpha=.94)
        fig.colorbar(im,ax=ax,label="最大压缩主应力 / 参考密度（m²/s²）",shrink=.85)
    for path,col in zip(paths[:3],colors):
        data=summary[path.parent.name]; n=data["mesh"]["n"]
        with h5py.File(path) as f:
            p=f["pure_side_profiles"][1,1,:-4];s=f["profile_s"][:-4]
            ax=axes[0,1]
            for side in [s<0,s>0]:
                ax.plot(s[side],p[side,3],color=col,lw=1.45,label=str(n)+" 格" if side[0] else None)
            ax=axes[1,0]; ax.plot(f["diagnostic_time"][:],abs(f["peak"][:,0]),color=col,lw=1.25,label=f"{n} 格")
    ax=axes[0,1];ax.axvline(0,color="#324a59",lw=.9,ls="--");ax.legend()
    ax.set(title="τ = 0.40 s，x = 0.25 m 的两侧剖线",xlabel="门法向 s（m），负侧为出口",ylabel="最小比主应力（m²/s²）")
    ax=axes[1,0];ax.set(xlabel="门心固有时 τ（s）",ylabel="比主应力绝对峰值（m²/s²）",title="全截面的瞬时最大应力");ax.legend()
    ax=axes[1,1]
    with h5py.File(fine) as f:
        d=f["pure_side_profiles"][1,1,:-4];s=f["profile_s"][:-4]
        for j,label,color in [(1,"共同门坐标的法向速度","#ac491f"),(2,"各侧欧拉观测者的法向速度","#147c82")]:
            for side in [s<0,s>0]:
                ax.plot(s[side],d[side,j],color=color,label=label if side[0] else None)
    ax.axvline(0,color="#324a59",lw=.9,ls="--");ax.legend(fontsize=9)
    ax.set(xlabel="门法向 s（m），负侧为出口",ylabel="法向速度（c）",title="同一剖线上的速度（256 格）")
    for ax in (axes[0,1],axes[1,0],axes[1,1]):ax.grid(alpha=.2)
    fig.suptitle("零厚翻转门的水平直径截面 · 中心相对论组",fontsize=16)
    fig.savefig(root/"接缝诊断.png",dpi=160);plt.close(fig)


def movie(root,path):
    from PIL import Image,ImageDraw,ImageFont
    import imageio_ffmpeg
    from matplotlib import colormaps
    # Render in material coordinates so a pixel follows the same parcel.
    size=576;width,height=1344,766;left=(58,731);top=88
    fonts=[ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",n) for n in (16,20,26)]
    base=Image.new("RGB",(width,height),"#f5f5f2");draw=ImageDraw.Draw(base)
    tables=[]
    with h5py.File(path) as f:
        cfg=json.loads(f.attrs["configuration"]);n=cfg["n"]
        limit=float(abs(f["peak"][:,0]).max())
        vmax=0.
        for i in range(len(f["time"])):
            _,high=principal(f["stress_over_density_xx_yy_ss_xs"][i])
            vmax=max(vmax,float(high.max()))
        for x,title,name,cap in zip(left,("压缩主应力 / 参考密度","拉伸主应力 / 参考密度"),
                                     ("magma","viridis"),(limit,vmax)):
            draw.text((x,44),title,fill="#182832",font=fonts[2])
            table=np.uint8(colormaps[name](np.linspace(0,1,256))[:,:3]*255)
            tables.append(table)
            bar=Image.fromarray(table[np.linspace(0,255,size).astype(int)][None,:,:]).resize((size,12))
            base.paste(bar,(x,top+size+10))
            draw.text((x,top+size+24),"0",fill="#24343a",font=fonts[0])
            draw.text((x+size,top+size+24),f"{cap:.3f} m²/s²",fill="#24343a",font=fonts[0],anchor="ra")
        draw.text((left[0],721),"材料坐标：水平 X、竖直 S，各宽 0.88 m。青线为此刻穿过材料的接缝。",fill="#24343a",font=fonts[1])
        pix=(np.arange(size)+.5)*n/size
        X,S=np.meshgrid(pix,pix[::-1])
        ix,iz=X.astype(int),S.astype(int);u,v=X-ix,S-iz
        even=(ix+iz)%2==0;second=np.where(even,v>u,u+v>1)
        indices=(ix*n+iz)*2+second
        # Same P1 interpolation as the solver, including alternating diagonals.
        ids=f["triangles"][:][indices];ref=f["reference_xs"][:][ids]
        xx=.88*(X/n-.5);ss=.88*(S/n-.5)
        dx=ref[:,:,1:,0]-ref[:,:,:1,0];ds=ref[:,:,1:,1]-ref[:,:,:1,1]
        den=dx[:,:,0]*ds[:,:,1]-dx[:,:,1]*ds[:,:,0]
        du=((xx-ref[:,:,0,0])*ds[:,:,1]-(ss-ref[:,:,0,1])*dx[:,:,1])/den
        dv=(dx[:,:,0]*(ss-ref[:,:,0,1])-ds[:,:,0]*(xx-ref[:,:,0,0]))/den
        weights=np.stack((1-du-dv,du,dv),axis=-1)
        dest=root/"水平直径过门.mp4"
        cmd=[imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
             "-s",f"{width}x{height}","-r","60","-i","-","-an","-c:v","libx264","-preset","fast",
             "-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i,t in enumerate(f["time"][:]):
                low,high=principal(f["stress_over_density_xx_yy_ss_xs"][i])
                s=(f["x_s_vx_vs"][i,:,1][ids]*weights).sum(axis=-1)
                side=s>0;line=np.zeros_like(side)
                line[:,1:]|=side[:,1:]!=side[:,:-1];line[1:]|=side[1:]!=side[:-1]
                canvas=base.copy()
                for x,arr,table,cap in zip(left,(-low,high),tables,(limit,vmax)):
                    rgb=table[np.uint8(np.clip(arr/cap,0,1)*255)][indices]
                    rgb[line]=(72,240,245)
                    canvas.paste(Image.fromarray(rgb),(x,top))
                d=ImageDraw.Draw(canvas)
                d.text((left[0],10),"中心相对论组   |   平面应变   |   256 × 256 格",fill="#354b58",font=fonts[0])
                d.text((width-40,12),f"τ = {t:+.3f} s    ·    半速播放",fill="#24343a",font=fonts[1],anchor="ra")
                frame=canvas.tobytes()
                proc.stdin.write(frame);proc.stdin.write(frame)
            proc.stdin.close()
            if proc.wait():raise RuntimeError("Video encoding failed")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path)
    a=p.parse_args();paths=[a.root/name/"diameter.h5" for name in
        ("n64_hz480","n128_hz960","n256_hz1920","n128_hz1920")]
    summary={}
    for path in paths:
        with h5py.File(path) as f:
            if not f.attrs["complete"]:raise ValueError(path)
            summary[path.parent.name]=summarize(f)
    save_report(a.root,summary)
    figure(a.root,paths,summary)
    movie(a.root,paths[2])
