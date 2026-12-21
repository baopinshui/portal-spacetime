"""On-demand display exports from an accepted implicit-steel state."""
import msvcrt
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import h5py

from queue_ui import STEEL_CASES,RIM,read
from preview_three import export_direction
from run import write_json


def copy_display(f, request, solver=None):
    """Only the HDF5 owner reads a live file. Publish a closed, display-only copy."""
    folder=request/'steel'
    folder.mkdir(exist_ok=True)
    tmp=folder/'simulation.partial'
    with h5py.File(tmp,'w') as view:
        for key,value in f.attrs.items():view.attrs[key]=value
        mesh=view.create_group('mesh')
        for name in ('reference','mass','tets','te','edges'):f.copy(f['mesh'][name],mesh,name=name)
        tr=view.create_group('trajectory')
        for name in ('time','q','fields'):f.copy(f['trajectory'][name],tr,name=name)
        last=int(f.attrs['last_frame'])
        if solver is None and not f.attrs['complete']:
            last=int(f['checkpoints'][f.attrs['committed_checkpoint']].attrs['frame'])
        if solver is not None and solver.time>float(tr['time'][last])+1e-13:
            last+=1
            for ds in tr.values():ds.resize(last+1,axis=0)
            tr['time'][last]=solver.time
            tr['q'][last]=solver.arr['q'].get()
            tr['fields'][last]=solver.fields().get()
        view.attrs['last_frame']=last
        if last<1:raise ValueError('至少需要两个已保存的时刻')
    tmp.replace(folder/'simulation.h5')


def serve_request(out):
    work=out.path.parent.parent/'当前预览'
    for marker in work.glob('request-*/REQUEST'):
        request=marker.parent
        try:marker.unlink()
        except FileNotFoundError:continue
        try:copy_display(out.f,request,out.solver)
        except Exception as exc:
            if request.exists():write_json(request/'error.json',dict(error=str(exc)))


def refresh(root,case):
    label=dict(STEEL_CASES)[case].split(' · ')[1]
    folder=root/case
    source=folder/'steel/simulation.h5'
    work=folder/'当前预览'
    work.mkdir(parents=True,exist_ok=True)
    status=work/'status.json'
    with (work/'refresh.lock').open('a+b') as lock:
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return
        last=read(status)
        links={k:last[k] for k in ('preview','scene') if k in last}
        def report(stage,**data):write_json(status,dict(links,status=stage,**data))
        try:
            report('正在提取显示数据')
            with tempfile.TemporaryDirectory(dir=work,prefix='request-') as scratch:
                request=Path(scratch)
                copy=request/'steel/simulation.h5'
                (request/'REQUEST').touch()
                while not copy.exists():
                    failure=read(request/'error.json')
                    if failure:raise RuntimeError(failure['error'])
                    if (folder/'steel/summary.json').exists():
                        # Completion metadata is published before the HDF5 handle is closed.
                        if not (source.parent/'run.lock').exists():
                            with h5py.File(source,'r') as f:copy_display(f,request)
                            break
                    else:
                        # While paused, exclude a concurrent queue restart during the read.
                        with (root/'queue.lock').open('a+b') as queue:
                            queue.seek(0)
                            try:msvcrt.locking(queue.fileno(),msvcrt.LK_NBLCK,1)
                            except OSError:pass
                            else:
                                if not copy.exists():
                                    if (source.parent/'run.lock').exists():raise RuntimeError('求解进程已退出，运行锁仍在，请检查日志')
                                    with h5py.File(source,'r') as f:copy_display(f,request)
                                break
                    time.sleep(.5)
                with h5py.File(copy,'r') as f:
                    end=float(f['trajectory/time'][int(f.attrs['last_frame'])])
                dest=work/f'{end:.9f}s'
                dest.mkdir(exist_ok=True)
                html=dest/f'{label}预览.html'
                scene=dest/'v3.3场景'
                if not html.is_file():
                    report('正在生成预览 HTML',time=end)
                    export_direction(copy.parent,label,paused=True,source_path=source).replace(html)
                links['preview']=str(html)
                if not (scene/'scene.json').is_file():
                    report('正在生成光追场景',time=end)
                    stage=dest/'v3.3场景.partial'
                    subprocess.run([sys.executable,str(RIM.parent/'material-view/export.py'),str(copy),str(stage),'--allow-checkpoint'],check=True)
                    manifest=stage/'result.material.json'
                    write_json(manifest,read(manifest)|dict(source=str(source)))
                    stage.rename(scene)
                links['scene']=str(scene)
                report('更新完成',time=end)
        except Exception as exc:
            report('更新失败',error=str(exc))
            raise


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('case',choices=dict(STEEL_CASES))
    args=parser.parse_args()
    refresh(args.root,args.case)
