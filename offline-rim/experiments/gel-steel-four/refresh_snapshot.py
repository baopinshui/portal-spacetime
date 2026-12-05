"""Export a consistent display snapshot while preserving the user's run/pause choice."""
import json
import msvcrt
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import h5py
from queue_ui import RIM, read, write_json
from preview_three import export_direction


def refresh(root):
    folder=root/'gel_normal_face'/'gel'
    source=folder/'simulation.h5'
    work=root/'当前预览'
    work.mkdir(parents=True,exist_ok=True)
    status=work/'status.json'
    def report(phase,**extra):
        write_json(status,dict(status=phase,pid=os.getpid(),**extra))
    with (work/'refresh.lock').open('a+b') as guard:
        guard.seek(0)
        try:msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return
        try:
            if not source.exists():raise ValueError('尚无可导出的计算结果')
            scratch=work
            if shutil.disk_usage(scratch).free<source.stat().st_size+(2<<30):
                raise RuntimeError('E 盘临时空间不足，请留出一个结果文件大小加 2 GiB 后再更新')
            with tempfile.TemporaryDirectory(dir=scratch,prefix='rim-display-') as tmp:
                copy=Path(tmp)/'gel'/'simulation.h5'
                copy.parent.mkdir()
                marker=folder/'STOP'
                owned=False
                try:
                    # Only the private STOP is removed. User PAUSE always takes priority.
                    if (folder/'run.lock').exists() and not (root/'PAUSE').exists() and not marker.exists():
                        marker.touch(exist_ok=False)
                        owned=True
                    report('等待保存断点')
                    with (root/'queue.lock').open('a+b') as queue:
                        while True:
                            queue.seek(0)
                            try:msvcrt.locking(queue.fileno(),msvcrt.LK_NBLCK,1);break
                            except OSError:time.sleep(1)
                        if (folder/'run.lock').exists():raise RuntimeError('求解器未正常关闭，请检查运行日志')
                        size=source.stat().st_size
                        report('正在复制断点',progress='E 盘，0%')
                        with source.open('rb') as src,copy.open('wb') as dst:
                            copied=0;last_report=time.monotonic()
                            while block:=src.read(8<<20):
                                dst.write(block)
                                copied+=len(block)
                                if time.monotonic()-last_report>=2:
                                    report('正在复制断点',progress=f'E 盘，{copied/1e9:.2f} / {size/1e9:.2f} GB（{copied/size:.0%}）')
                                    last_report=time.monotonic()
                        if copied!=size:raise IOError('断点副本长度不符')
                finally:
                    if owned:
                        marker.unlink(missing_ok=True)
                        if not (root/'PAUSE').exists() and read(root/'queue.json').get('status')=='已暂停，可继续':
                            with (root/'worker.log').open('a',encoding='utf8') as log:
                                subprocess.Popen([sys.executable,'-u',str(Path(__file__).with_name('queue_ui.py')),'worker','--output',str(root)],
                                                 stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                with h5py.File(copy,'r+') as f:
                    complete=bool(f.attrs['complete'])
                    if not complete:
                        checkpoint=f['checkpoints'][f.attrs['committed_checkpoint']]
                        f.attrs['last_frame']=checkpoint.attrs['frame']
                    index=int(f.attrs['last_frame'])
                    if index<1:raise ValueError('至少需要两个已保存的时刻')
                    end=float(f['trajectory/time'][index])
                dest=work/f'{end:.9f}s'
                scene=dest/'v3.3场景'
                dest.mkdir(exist_ok=True)
                html=dest/'法向预览.html'
                if not html.exists():
                    report('正在生成预览 HTML',time=end)
                    local_html=export_direction(copy.parent,'法向',paused=not complete)
                    Path(local_html).replace(html)
                if not (scene/'scene.json').is_file():
                    staging=dest/'v3.3场景.partial'
                    report('正在生成光追场景',time=end,preview=str(html))
                    subprocess.run([sys.executable,str(RIM.parent/'material-view/export.py'),str(copy),str(staging),'--allow-checkpoint'],check=True)
                    manifest=staging/'result.material.json'
                    meta=read(manifest);meta['source']=str(source)
                    write_json(manifest,meta)
                    staging.rename(scene)
                report('更新完成',time=end,preview=str(html),scene=str(scene))
        except Exception as exc:
            report('更新失败',error=str(exc))
            raise

if __name__=='__main__':refresh(Path(sys.argv[1]))
