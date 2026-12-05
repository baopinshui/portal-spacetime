"""Visible local progress window; the worker survives closing this window."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import tkinter as tk
from tkinter import ttk

def read_json(path):
    try:return json.loads(path.read_text(encoding='utf8'))
    except (OSError,ValueError):return {}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--start',action='store_true')
    ap.add_argument('--resume-exterior',action='store_true')
    args=ap.parse_args();folder=args.output;folder.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent;worker=None;log=None
    app=tk.Tk();app.title('传送门 · 三方向凝胶计算进度');app.geometry('850x620');app.minsize(760,570)
    app.configure(bg='#f4f6f9');style=ttk.Style();style.theme_use('clam')
    style.configure('TFrame',background='#f4f6f9');style.configure('TLabel',background='#f4f6f9',font=('Microsoft YaHei UI',11))
    style.configure('Title.TLabel',font=('Microsoft YaHei UI',18,'bold'))
    outer=ttk.Frame(app,padding=24);outer.pack(fill='both',expand=True)
    title=ttk.Label(outer,text='正在启动计算…',style='Title.TLabel');title.pack(anchor='w')
    ttk.Label(outer,text='凝胶 0.88 m · 初速 3 m/s · R=2 m · a=0.09 m · 新度规',padding=(0,10)).pack(anchor='w')
    ttk.Label(outer,text='形变稳定则提前结束，数值失败则保留最后有效状态。').pack(anchor='w')
    from run_three import CASES
    displays=[]
    for mode,label in CASES:
        frame=ttk.Frame(outer,padding=(0,15,0,0));frame.pack(fill='x')
        line=ttk.Label(frame,text=label+' — 等待');line.pack(anchor='w')
        bar=ttk.Progressbar(frame,maximum=5,mode='determinate');bar.pack(fill='x',pady=6)
        detail=ttk.Label(frame,text='');detail.pack(anchor='w');displays.append((mode,label,line,bar,detail))
    foot=ttk.Label(outer,text='',wraplength=790);foot.pack(anchor='w',pady=(18,8))
    ttk.Button(outer,text='打开 E 盘结果文件夹',command=lambda:os.startfile(folder)).pack(anchor='w')
    from preview_three import NAME
    preview=folder/NAME
    preview_button=ttk.Button(outer,text='打开三方向预览 HTML',state='disabled',command=lambda:os.startfile(preview))
    preview_button.pack(anchor='w',pady=4)
    ttk.Label(outer,text='三组结束后自动生成预览。关闭此窗口可让计算继续在后台运行。',wraplength=790).pack(anchor='w',pady=6)
    if args.start:
        if (folder/'batch.lock').exists():raise RuntimeError('A worker lock already exists; refusing a second launch')
        log=(folder/'worker.log').open('a',encoding='utf8')
        python=Path(sys.executable).with_name('python.exe')
        worker=subprocess.Popen([str(python),'-u',str(here/'run_three.py'),'--run','--output',str(folder)]+(['--resume-exterior'] if args.resume_exterior else []),
            cwd=here,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    (folder/'window.json').write_text(json.dumps(dict(window_pid=os.getpid(),worker_pid=worker.pid if worker else None,
        visible=True,output=str(folder)),ensure_ascii=False),encoding='utf8')
    def duration(seconds):
        if seconds is None:return '—'
        seconds=max(0,int(seconds));return f'{seconds//3600}小时{seconds%3600//60}分{seconds%60}秒'
    names={'running':'计算中','settled':'形变已稳定','time_limit_unsettled':'达到时限，尚未稳定',
        'truncated_numerical':'数值停止，已保留有效结果','failed':'执行失败','paused':'已暂停'}
    def update():
        batch=read_json(folder/'batch-status.json');bs=batch.get('status')
        title.configure(text={'running':'计算进行中','exporting':'正在生成预览','finished':'三组计算已结束','failed':'计算任务停止，请查看原因'}.get(bs,'正在初始化 GPU 与网格…'))
        if bs=='finished' and preview.is_file():preview_button.configure(state='normal')
        for mode,label,line,bar,detail in displays:
            state=read_json(folder/mode/'gel'/'status.json');status=state.get('status');t=state.get('t',0)
            line.configure(text=f'{label} — {names.get(status,"等待 / 初始化")}')
            limit=state.get('end',state.get('end_requested',5))
            bar.configure(maximum=limit,value=t)
            text=f'物理时间 {t:.6f} / {limit:g} s　已用 {duration(state.get("wall_seconds"))}' if state else ''
            if status=='running':text+='　算至时限 预计还需 '+duration(state.get('remaining_wall_seconds'))
            if state.get('cutoff'):text+='\n停止原因：'+state['cutoff']['reason']
            if state.get('error'):text+='\n'+state['error']
            detail.configure(text=text,wraplength=790)
        error=batch.get('error','')
        if worker and worker.poll() is not None and bs not in ['finished','failed']:
            error=f'后台进程已退出（代码 {worker.returncode}），详情见 worker.log。'
            title.configure(text='后台进程已退出')
        foot.configure(text=error or '结果保存：'+str(folder))
        app.after(1000,update)
    update();app.lift();app.mainloop()
    if log:log.close()

if __name__=='__main__':main()
