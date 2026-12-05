"""Run independent cases automatically and record each child's outcome on disk."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
import threading

HERE=Path(__file__).resolve().parent
DEFAULT=Path("E:/传送门计算结果/零厚翻转中心扫过-20261126")
PRODUCTION_DEFAULT=Path("E:/传送门计算结果/零厚翻转正式分辨率-20261128")
LOCK=threading.Lock()


def jobs(mode):
    if mode=="production":
        items=[("hard_center",["hard.py","{out}","--degree","16","--hz","240","--end","48"])]
        for name,law,radius,offset in [("rel_center","rel",3,0),("soft_center","soft",3,0),
                                       ("rel_flip_edge_far","rel",2,1)]:
            items.append((name,["run.py",law,"{out}","--n","48","--hz","60","--substeps","5",
                                "--start","-6","--end","48","--radius",str(radius),"--offset",str(offset),
                                "--speed","0.4","--threads","8","--backend","cuda"]))
        return items
    if mode=="main":
        return [("hard",["hard.py","{out}","--degree","12","--hz","240"]),
                *[(name,["run.py",name,"{out}","--n","8","--substeps","3","--threads","4"]) for name in ("rel","soft")]]
    if mode=="impact":
        return [(name+"_n16",["run.py",name,"{out}","--n","16","--substeps","5","--threads","4",
                              "--start","-2","--end","3"]) for name in ("rel","soft")]
    return [("hard_refined",["hard.py","{out}","--degree","16","--hz","480","--end","6"]),
            *[(name+"_refined",["run.py",name,"{out}","--n","12","--substeps","4","--threads","3","--end","6"]) for name in ("rel","soft")],
            *[(name+"_time",["run.py",name,"{out}","--n","8","--substeps","6","--threads","3","--end","6"]) for name in ("rel","soft")]]


def production_complete(folder,name):
    """Verify the saved run parameters and the final data before advancing."""
    import h5py
    final=folder/"simulation.h5"
    if not final.exists():
        return False
    with h5py.File(final,"r") as h:
        summary=json.loads(h.attrs["summary_json"])
        t=h["t"]
        ok=bool(h.attrs["complete"] and summary["complete"] and t[0]==-6 and t[-1]==48)
        if name=="hard_center":
            ok=ok and (h.attrs["degree"],summary["hz"],len(t),h.attrs["fracture"],
                       h.attrs["thickness_m"],h["elastic_state"].shape)==(16,240,12961,False,0,(12961,575,3))
        else:
            cfg=json.loads(h.attrs["config_json"])
            expected_geometry=(2,1) if name=="rel_flip_edge_far" else (3,0)
            ok=ok and (cfg["axis_distance_m"],cfg["center_offset_m"])==expected_geometry
            ok=ok and (cfg["case"],cfg["n"],cfg["Hz"],cfg["dt"],cfg["thickness_m"],cfg["fracture"],
                       h["q_v"].shape,h["tetrahedra"].shape,int(h.attrs["last_checkpoint"]))==(
                           "soft" if name=="soft_center" else "rel",48,60,1/300,0,False,
                           (3241,49**3,6),(6*48**3,4),3240)
        if not ok:
            raise ValueError(f"Formal run parameters or final data do not match: {final}")
    # The solver commits the HDF5 before the sidecar. Recover the sidecar if
    # the controller was interrupted between these two independent file writes.
    if not (folder/"summary.json").exists():
        from storage import save_json
        save_json(folder/"summary.json",summary)
    return True


def batch(root,mode):
    root.mkdir(parents=True,exist_ok=True)
    status={}
    status_file=root/("batch-"+mode+".json")
    def record(name,**values):
        with LOCK:
            status.setdefault(name,{}).update(values,updated=datetime.now(timezone.utc).isoformat())
            temp=status_file.with_suffix(".tmp")
            temp.write_text(json.dumps(status,indent=2),encoding="utf8")
            os.replace(temp,status_file)
    def location(name):
        return root/name if mode in ("main","production") else root/"verification"/name
    def command_for(name,args):
        return [sys.executable,"-u",str(HERE/args[0]),*[str(location(name)) if a=="{out}" else a for a in args[1:]]]
    def work(job):
        name,args=job
        out=location(name)
        out.mkdir(parents=True,exist_ok=True)
        def complete():
            if mode=="production":return production_complete(out,name)
            return (out/"simulation.h5").is_file() and (out/"summary.json").is_file() and json.loads((out/"summary.json").read_text()).get("complete")
        command=command_for(name,args)
        try:
            if complete():
                record(name,state="complete",output=str(out));return True
            with (out/"worker.log").open("a",encoding="utf8") as log:
                proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
                record(name,state="running",pid=proc.pid,output=str(out),command=command)
                code=proc.wait()
            ok=code==0 and complete()
            record(name,state="complete" if ok else "failed",returncode=code);return ok
        except Exception as error:
            record(name,state="failed",error=str(error));return False
    # A second submission cannot launch the same batch over its live files.
    with (root/(mode+".lock")).open("a+b") as lock:
        if lock.tell()==0:lock.write(b"0");lock.flush()
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        items=jobs(mode)
        for name,args in items:record(name,state="queued",output=str(location(name)),command=command_for(name,args))
        with ThreadPoolExecutor(max_workers=1 if mode=="production" else 3) as pool:
            outcomes=list(pool.map(work,items))
    return all(outcomes)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path)
    p.add_argument("--mode",choices=["main","verification","impact","all","production"],default="all")
    a=p.parse_args()
    if a.output is None:a.output=PRODUCTION_DEFAULT if a.mode=="production" else DEFAULT
    modes=("main","verification","impact") if a.mode=="all" else (a.mode,)
    results=[batch(a.output,mode) for mode in modes]
    if a.mode=="all" and all(results):
        for script in ("verify.py","report.py"):
            subprocess.run([sys.executable,str(HERE/script),str(a.output)],check=True)
    sys.exit(0 if all(results) else 1)
