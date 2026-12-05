"""A visible one-case runner with automatic standalone preview export."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import tkinter as tk
from tkinter import ttk

def read(path):
    try:return json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):return {}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--attach',action='store_true',help='Show progress for an existing worker; never launch another one')
    args=ap.parse_args()
    here=Path(__file__).resolve().parent;solver=here.parents[1];folder=args.output
    folder.mkdir(parents=True,exist_ok=True)
    if not args.attach and (folder/'job.json').exists():raise RuntimeError('This run directory has already been launched')
    if args.attach and not (folder/'job.json').exists():raise RuntimeError('No existing job to attach to')
    python=Path(sys.executable).with_name('python.exe');html=solver/'慢波速门框预览.html'
    app=tk.Tk();app.title('传送门 · 慢波速试算与预览');app.geometry('830x470');app.minsize(770,440)
    style=ttk.Style();style.theme_use('clam');style.configure('TLabel',font=('Microsoft YaHei UI',11));style.configure('Title.TLabel',font=('Microsoft YaHei UI',18,'bold'))
    outer=ttk.Frame(app,padding=24);outer.pack(fill='both',expand=True)
    title=ttk.Label(outer,text='慢波速试算：正在启动',style='Title.TLabel');title.pack(anchor='w')
    ttk.Label(outer,text='上图方向 · 门外沿径向向内 · 初速 3 m/s · 纵波速 0.75 m/s',padding=(0,14)).pack(anchor='w')
    ttk.Label(outer,text='原凝胶任务已保存断点并停止。本次保持 64³ 网格及新门框度规。').pack(anchor='w')
    bar=ttk.Progressbar(outer,maximum=5);bar.pack(fill='x',pady=20)
    line=ttk.Label(outer,text='初始化网格与 GPU…');line.pack(anchor='w')
    details=ttk.Label(outer,text='',wraplength=775);details.pack(anchor='w',pady=12)
    button=ttk.Button(outer,text='打开预览 HTML',state='disabled',command=lambda:os.startfile(html));button.pack(anchor='w',pady=8)
    ttk.Label(outer,text='结束后自动生成预览 HTML，点击上方按钮打开。关闭窗口不会中断计算或导出。',wraplength=775).pack(anchor='w',pady=8)
    ttk.Label(outer,text='结果：'+str(folder),wraplength=775).pack(anchor='w')
    log=None;worker=None
    # The independent worker owns simulation AND export, so it survives this UI closing.
    if not args.attach:
        log=(folder/'worker.log').open('a',encoding='utf8')
        worker=subprocess.Popen([str(python),'-u',str(here/'worker.py'),'--output',str(folder),'--html',str(html)],
            cwd=solver,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    (folder/'window.json').write_text(json.dumps(dict(pid=os.getpid(),worker_pid=worker.pid if worker else read(folder/'job.json').get('pid'),attached=args.attach),indent=2),encoding='utf8')
    def duration(seconds):
        seconds=int(max(0,seconds));return f'{seconds//3600}小时{seconds%3600//60}分{seconds%60}秒'
    def update():
        job=read(folder/'job.json');state=read(folder/'gel'/'status.json');phase=job.get('status','starting')
        names={'starting':'正在启动','running':'计算中','exporting':'正在生成预览','finished':'结果与预览已就绪','failed':'执行停止'}
        title.configure(text='慢波速试算：'+names.get(phase,phase));bar['value']=state.get('t',0)
        limit=state.get('end',state.get('end_requested',5))
        bar.configure(maximum=limit)
        text=f'物理时间 {state.get("t",0):.6f} / {limit:g} s　已用 {duration(state.get("wall_seconds",0))}'
        if state.get('status')=='running':text+='　算满上限预计还需 '+duration(state.get('remaining_wall_seconds',0))
        line.configure(text=text)
        message='连续稳定则提前停止；数值失败时截止最后有效状态，仍导出预览。'
        if state.get('cutoff'):message='数值截断：'+state['cutoff']['reason']
        if state.get('status')=='settled':message='已满足内部形变稳定判据。'
        if job.get('error'):message=job['error']
        if phase=='finished':button.configure(state='normal')
        if worker is not None and worker.poll() is not None and phase not in ['finished','failed']:
            title.configure(text='后台进程已退出');message='请查看结果文件夹中的 worker.log。'
        details.configure(text=message)
        (folder/'window-status.json').write_text(json.dumps(dict(pid=os.getpid(),phase=phase,displayed_time=state.get('t',0),
            title=title.cget('text'),line=line.cget('text'),updated_unix=time.time()),ensure_ascii=False),encoding='utf8')
        app.after(1000,update)
    update();app.lift();app.mainloop()
    if log:log.close()

if __name__=='__main__':main()
