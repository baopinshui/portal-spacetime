"""Run, resume and monitor the low-speed gel or three implicit steel impacts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys

FOLDER=Path(__file__).resolve().parent
RIM=FOLDER.parents[1]
sys.path.insert(0,str(RIM))
from model import load_config,production_plan
from run import run_one,write_json

OUTPUT=Path('E:/传送门计算结果/凝胶低速与钢铁三方向-20261119')
CASES=[('gel_normal_face','凝胶 · 法向')]
STEEL_CASES=[('steel_exterior_radial','钢铁 · 门外径向'),('steel_interior_radial','钢铁 · 门内径向'),('steel_normal_face','钢铁 · 法向')]

def read(path):
    try:return json.loads(path.read_text(encoding='utf8'))
    except (OSError,ValueError):return {}

def display_files(root,case,label,material):
    from preview_three import export_direction
    folder=root/case
    source=folder/material/'simulation.h5'
    status=folder/'display.json'
    try:
        write_json(status,dict(status='正在生成预览'))
        preview=export_direction(source.parent,label.split(' · ')[1])
        write_json(status,dict(status='正在生成 v3.3 场景',preview=str(preview)))
        target=folder/'v3.3场景'
        if not (target/'scene.json').exists():
            staging=folder/'v3.3场景.partial'
            subprocess.run([sys.executable,str(RIM.parent/'material-view/export.py'),str(source),str(staging)],check=True)
            staging.rename(target)
        write_json(status,dict(status='导出完成',preview=str(preview),scene=str(target)))
    except Exception as exc:
        write_json(status,read(status)|dict(status='导出失败',error=str(exc)))
        raise

def worker(root,cases=CASES):
    import gc
    root.mkdir(parents=True,exist_ok=True)
    with (root/'queue.lock').open('a+b') as lock:
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return  # Another worker owns this queue.
        stop=root/'PAUSE'
        stop.unlink(missing_ok=True)
        status=root/'queue.json'
        try:
            with ThreadPoolExecutor(max_workers=1) as exports:
                pending=[]
                for case,label in cases:
                    if stop.exists():raise InterruptedError('已暂停在组间边界')
                    material=case.split('_')[0];folder=root/case
                    if (folder/'SKIP').is_file():continue
                    cfg=load_config(FOLDER/(case+'.json'))
                    write_json(status,dict(status='计算中',current=label,pid=os.getpid()))
                    if not (folder/material/'summary.json').exists():
                        resume=(folder/material/'simulation.h5').exists()
                        callback=None
                        if material=='steel':
                            from steel_display import serve_request
                            callback=serve_request
                        run_one(cfg,material,folder,resume,queue_stop=stop,on_progress=callback)
                        from backend import cp
                        gc.collect();cp.get_default_memory_pool().free_all_blocks()
                    if read(folder/'display.json').get('status')!='导出完成':
                        pending.append(exports.submit(display_files,root,case,label,material))
                write_json(status,dict(status='计算已结束，正在检查导出',pid=os.getpid()))
                for job in pending:job.result()
            write_json(status,dict(status='全部完成'))
        except InterruptedError as exc:
            write_json(status,dict(status='已暂停，可继续',detail=str(exc)))
        except BaseException as exc:
            write_json(status,dict(status='任务停止',error=str(exc)))
            raise

def monitor(root,start,steel=False):
    import tkinter as tk
    from tkinter import ttk,messagebox
    app=tk.Tk();app.title('撞框进度 · '+('GPU 隐式钢铁' if steel else '低速凝胶'))
    outer=ttk.Frame(app,padding=18);outer.pack(fill='both',expand=True)
    banner=ttk.Label(outer,font=('Microsoft YaHei UI',15));banner.pack(anchor='w')
    rows=[]
    def open_case(case,key):
        value=read(root/case/'display.json').get(key) or read(root/case/'当前预览/status.json').get(key)
        if value and Path(value).exists():os.startfile(value)
    def refresh_steel(case):
        try:
            with (root/'snapshot.log').open('a',encoding='utf8') as log:
                subprocess.Popen([str(Path(sys.executable).with_name('python.exe')),'-u',str(FOLDER/'steel_display.py'),str(root),case],
                    stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as exc:messagebox.showerror('更新失败',str(exc))
    for case,label in (STEEL_CASES if steel else CASES):
        cfg=load_config(FOLDER/(case+'.json'));limit=cfg['solver']['duration']
        ttk.Label(outer,text=f"{label}    {cfg['body']['speed']:g} m/s").pack(anchor='w',pady=(12,0))
        bar=ttk.Progressbar(outer,length=620,maximum=limit);bar.pack(fill='x')
        detail=ttk.Label(outer,wraplength=640);detail.pack(anchor='w')
        actions={}
        rows.append((case,limit,bar,detail,actions))
        if steel:
            buttons=ttk.Frame(outer);buttons.pack(anchor='w')
            actions['refresh']=ttk.Button(buttons,text='更新预览 HTML 和光追数据',command=lambda c=case:refresh_steel(c))
            actions['refresh'].pack(side='left')
            for key,text in [('preview','打开预览 HTML'),('scene','打开 v3.3 场景文件夹')]:
                actions[key]=ttk.Button(buttons,text=text,command=lambda c=case,k=key:open_case(c,k))
                actions[key].pack(side='left')
    def open_results():
        if root.exists():os.startfile(root)
    ttk.Button(outer,text='打开结果文件夹',command=open_results).pack(anchor='w',pady=10)
    def start_worker():
        try:
            root.mkdir(parents=True,exist_ok=True)
            with (root/'worker.log').open('a',encoding='utf8') as log:
                subprocess.Popen([str(Path(sys.executable).with_name('python.exe')),'-u',__file__,'worker','--output',str(root)]+(['--steel'] if steel else []),
                    stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as exc:messagebox.showerror('启动失败',str(exc))
    def pause_worker():
        if root.exists() and (read(root/'queue.json').get('status')=='计算中' or read(root/'当前预览/status.json').get('status') in ('等待保存断点','正在复制断点')):
            (root/'PAUSE').touch()
    ttk.Button(outer,text='暂停并保存',command=pause_worker).pack(anchor='w')
    resume_button=ttk.Button(outer,text='启动 / 从断点继续',command=start_worker)
    resume_button.pack(anchor='w')
    if not steel:
        def refresh():
            root.mkdir(parents=True,exist_ok=True)
            with (root/'snapshot.log').open('a',encoding='utf8') as log:
                subprocess.Popen([str(Path(sys.executable).with_name('python.exe')),'-u',str(FOLDER/'refresh_snapshot.py'),str(root)],
                                 stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        refresh_button=ttk.Button(outer,text='根据当前结果更新预览 HTML 和光追场景',command=refresh)
        refresh_button.pack(anchor='w',pady=6)
        snapshot_line=ttk.Label(outer,wraplength=640)
        snapshot_line.pack(anchor='w')
        def open_export(key):
            path=read(root/'当前预览/status.json').get(key)
            if path and Path(path).exists():os.startfile(path)
        links=ttk.Frame(outer);links.pack(anchor='w')
        html_button=ttk.Button(links,text='打开预览 HTML',command=lambda:open_export('preview'))
        scene_button=ttk.Button(links,text='打开 v3.3 场景文件夹',command=lambda:open_export('scene'))
        html_button.pack(side='left');scene_button.pack(side='left')
    if start:start_worker()
    names={'running':'计算中','initializing':'初始化','time_limit_unsettled':'达到时限','settled':'已稳定','truncated_numerical':'已保存最后有效状态','paused':'已暂停','failed':'失败','complete':'完成'}
    def update():
        batch=read(root/'queue.json')
        phase=batch.get('status','等待启动')
        if not steel:
            snapshot=read(root/'当前预览/status.json')
            stage=snapshot.get('status','')
            copying=stage in ('等待保存断点','正在复制断点')
            resume_button.configure(state='disabled' if copying else 'normal')
            refresh_button.configure(state='disabled' if copying or stage.startswith('正在生成') or not (root/'gel_normal_face/gel/simulation.h5').exists() else 'normal')
            html_button.configure(state='normal' if snapshot.get('preview') else 'disabled')
            scene_button.configure(state='normal' if snapshot.get('scene') else 'disabled')
            progress=snapshot.get('progress')
            if stage=='正在生成光追场景' and snapshot.get('preview'):
                info=read(Path(snapshot['preview']).parent/'v3.3场景.partial/export-progress.json')
                if info.get('total'):progress=f"{info['interval']} / {info['total']} 个时间段"
            snapshot_line.configure(text=' '.join(filter(None,[stage,progress, f"{snapshot['time']:.6f} s" if 'time' in snapshot else '',snapshot.get('error')])))
        if phase=='计算中' and (root/'PAUSE').exists():phase='正在暂停，等待断点保存及在途导出'
        banner.configure(text=' '.join(filter(None,[phase,batch.get('current'),batch.get('error')])))
        for case,limit,bar,detail,actions in rows:
            folder=root/case;state=read(folder/case.split('_')[0]/'status.json')
            t=state.get('t',0);bar.configure(value=t)
            display=read(folder/'display.json')
            info=' '.join(filter(None,[display.get('status'),display.get('error'),state.get('error'),(state.get('cutoff') or {}).get('reason')]))
            if steel:
                live=read(folder/'当前预览/status.json')
                for key in ('preview','scene'):
                    actions[key].configure(state='normal' if display.get(key) or live.get(key) else 'disabled')
                ready=state.get('status') in ('running','paused') and (folder/'steel/simulation.h5').exists()
                actions['refresh'].configure(state='normal' if ready else 'disabled')
                if live and not display.get('scene'):
                    stamp=f" {live['time']:.6f} s" if 'time' in live else ''
                    info+='　'+live['status']+stamp+' '+live.get('error','')
            if steel and state.get('status')=='running':
                seconds=int(state['wall_seconds'])
                info=f"已用 {seconds//3600}:{seconds//60%60:02}:{seconds%60:02}　{state['steps']} 步　最近一步 {state.get('implicit_iterations','–')} 次迭代　"+info
            phase_name='已保留断点，本轮跳过' if (folder/'SKIP').is_file() else names.get(state.get('status'),'等待')
            detail.configure(text=f"{phase_name}    {t:.6f} / {limit:g} 秒    "+info)
        app.after(1500,update)
    update();app.mainloop()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['start','monitor','worker','plan'])
    parser.add_argument('--steel',action='store_true')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    cases=STEEL_CASES if args.steel else CASES
    output=args.output or (Path('E:/传送门计算结果/钢铁隐式三方向') if args.steel else OUTPUT)
    if args.action=='worker':worker(output,cases)
    elif args.action=='plan':
        for case,label in cases:
            cfg=load_config(FOLDER/(case+'.json'));p=production_plan(cfg,case.split('_')[0])
            print(label,p['integration_mode'],cfg['body']['speed'],'m/s',cfg['solver']['duration'],'s',p['dt_seconds'],'s/step')
    else:monitor(output,args.action=='start',args.steel)
