"""Plot the two peak frames per case in undeformed material coordinates."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import numpy as np


def extract(root):
    import h5py
    results=json.loads((root/"stress-comparison.json").read_text())["principal_stress"]
    rows=[]
    for name,title in [("rel_n16","相对论材料"),("soft_n16","低速软材料"),("hard_refined","低速硬材料")]:
        hard=name.startswith("hard")
        with h5py.File(root/"verification"/name/"simulation.h5") as h:
            data=h["stress_Pa_xx_zz_xz"] if hard else h["stress_"+results[name]["summary"]["stress_unit"]]
            if not hard:
                ref=h["reference"][:][h["tetrahedra"][:]].mean(axis=1)
                bins=np.floor((ref[:,[0,2]]+.44)*16/.88).astype(int)
            for key in ["tension","compression"]:
                peak=results[name][key];i=int(np.argmin(abs(h["t"][:]-peak["t"])))
                s=data[i]
                if hard:
                    avg=(s[:,0]+s[:,1])/2
                    rad=np.hypot((s[:,0]-s[:,1])/2,s[:,2])
                    grid=np.maximum(0,avg+rad if key=="tension" else rad-avg).reshape(33,33)
                else:
                    eigen=np.linalg.eigvalsh(s[:,[[0,3,4],[3,1,5],[4,5,2]]])
                    values=eigen[:,-1] if key=="tension" else -eigen[:,0]
                    grid=np.zeros((16,16))
                    np.maximum.at(grid,(bins[:,1],bins[:,0]),values)
                rows.append(dict(title=title,mode=key,t=peak["t"],peak=abs(peak["signed"]),
                                 x=peak["material_position_m"][0],z=peak["material_position_m"][-1],
                                 grid=grid.tolist()))
    return rows


def draw(rows,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.ticker import MaxNLocator
    plt.rcParams.update({"font.family":FontProperties(fname="C:/Windows/Fonts/msyh.ttc").get_name(),
                         "axes.unicode_minus":False,"font.size":9})
    fig,axes=plt.subplots(2,3,figsize=(10,7.25))
    for col in range(3):
        pair=rows[2*col:2*col+2]
        limit=max(r["peak"] for r in pair)
        for row,r in enumerate(pair):
            ax=axes[row,col]
            grid=np.array(r["grid"])
            edge=.44 if len(grid)==16 else .44+.88/64
            im=ax.imshow(grid,origin="lower",extent=[-edge,edge,-edge,edge],interpolation="nearest",
                         cmap="magma",vmin=0,vmax=limit)
            ax.plot(r["x"],r["z"],"o",mfc="none",mec="cyan",ms=8,mew=1.3,clip_on=False)
            ax.set(xticks=[-.44,0,.44],yticks=[-.44,0,.44],xlim=(-.44,.44),ylim=(-.44,.44),xlabel="材料 x（m）")
            if col==0:ax.set_ylabel("材料 z（m）")
            unit="m²/s²" if col==0 else "Pa"
            title=("拉" if row==0 else "压")+f"  {r['peak']:.3g} {unit}    τ = {r['t']:.3f} s"
            if row==0:title=r["title"]+"\n"+title
            ax.set_title(title,fontsize=10)
            cb=fig.colorbar(im,ax=ax,fraction=.044,pad=.035)
            cb.locator=MaxNLocator(4);cb.update_ticks()
    fig.suptitle("零厚翻转门扫过方块时的主应力峰值",fontsize=16,y=.975)
    fig.subplots_adjust(left=.075,right=.955,top=.84,bottom=.14,wspace=.45,hspace=.36)
    fig.text(.07,.04,"每幅图取该组拉应力或压应力最大的存储时刻，颜色表示应力绝对值，青圈标出峰值。\n"
             "有限元组按初始 x、z 网格取各 y 位置的最大值。硬材料沿 y 均匀。相对论组显示应力除以参考密度。",fontsize=9)
    fig.savefig(out,dpi=160,facecolor="white")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path);p.add_argument("--draw",action="store_true");p.add_argument("--plotter")
    a=p.parse_args()
    if a.draw:draw(json.load(sys.stdin),a.data/"应力峰值位置.png")
    else:
        rows=extract(a.data)
        if a.plotter:
            subprocess.run([a.plotter,__file__,str(a.data),"--draw"],input=json.dumps(rows),text=True,check=True)
        else:draw(rows,a.data/"应力峰值位置.png")
