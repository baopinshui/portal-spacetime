"""Read-only live status window. Closing it leaves all solvers running."""
import ctypes, json, os, sys, time, traceback
from pathlib import Path
from worker import ready

def show(root,event):
    try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:pass
    import tkinter as tk
    app=tk.Tk()
    app.title('缩放门 · 三种材料的穿越进度')
    bg='#101923';fg='#EDF3F8';sub='#A3B8CD';panel='#1A2836'
    app.configure(bg=bg)
    def label(w,text,size=10,color=fg,bold=False,back=bg,**opts):
        return tk.Label(w,text=text,fg=color,bg=back,anchor='w',bd=0,highlightthickness=0,
             font=('Microsoft YaHei UI',size,'bold' if bold else 'normal'),**opts)
    def button(w,title,path,back):
        return tk.Button(w,text=title,command=lambda:os.startfile(path),relief='flat',cursor='hand2',
              font=('Microsoft YaHei UI',9),fg=fg,bg=back,activebackground='#365068',activeforeground=fg,padx=12,pady=4,bd=0)
    header=tk.Frame(app,bg=bg);header.pack(fill='x',padx=22,pady=(17,5))
    label(header,'Weyl 缩放门   /   方块穿越',15,fg,True).pack(side='left')
    button(header,'打开结果目录',root,'#283C50').pack(side='right')
    label(app,'边长 0.88 m    ·    初速 3 m/s    ·    真实光速    ·    B 门钟上限 5 s',10,sub).pack(anchor='w',padx=22,pady=(0,9))
    rows={}
    for key,title,tint in [('soft','不可破坏软材料','#5CE1CB'),('gel','凝胶','#8AB6FF'),('steel','金属  /  S235 钢','#FFC980')]:
        r=tk.Frame(app,bg=panel,padx=15,pady=11);r.pack(fill='x',padx=22,pady=5)
        top=tk.Frame(r,bg=panel);top.pack(fill='x')
        label(top,title,11,tint,True,panel).pack(side='left')
        button(top,'目录',root/key,'#293D50').pack(side='right')
        phase=label(top,'准备中',10,fg,True,panel);phase.pack(side='right',padx=(0,12))
        bar=tk.Canvas(r,width=620,height=7,bg='#364759',bd=0,highlightthickness=0)
        bar.pack(fill='x',pady=(9,8))
        fill=bar.create_rectangle(0,0,0,7,fill=tint,outline='')
        values=label(r,'',10,fg,False,panel);values.pack(anchor='w')
        info=label(r,'',9,sub,False,panel,wraplength=640,justify='left');info.pack(anchor='w',pady=(2,0))
        rows[key]=(phase,values,info,bar,fill,tint)
    label(app,'A 门直径由 3.734 m 收至 1.867 m    ·    关闭此窗口不影响后台计算',9,sub).pack(anchor='w',padx=22,pady=(9,16))
    names={'initializing':'初始化','running':'计算中','complete':'已完成','stopped':'无法推进 · 已保存','error':'异常停止'}
    def refresh():
        for k,(phase,val,info,bar,fill,tint) in rows.items():
            try:d=json.loads((root/k/'progress.json').read_text(encoding='utf8'))
            except (ValueError,OSError):continue
            t=d.get('t',0.);frac=t/5.
            stat=d.get('phase','')
            name=names.get(stat,'准备中')
            if stat in ('initializing','running') and time.time()-d.get('last_update',time.time())>90:
                name='长时间未更新'
            phase.configure(text=f'{name}    {frac:.2%}',fg=('#FF997D' if stat in ('stopped','error') else tint))
            bar.coords(fill,0,0,max(0,frac)*bar.winfo_width(),7)
            ta=d.get('t_A',0.);da=d.get('diameter_A',3.7335238)
            val.configure(text=f'B 门钟  {t:.6f} / 5 s      A 门钟  {ta:.5f} s      A 门直径  {da:.5f} m')
            wall=int(d.get('wall_s',0.));steps=d.get('steps',0)
            tail=d.get('tail_entry_B_clock',-1.)
            stage='后端已入门' if tail>=0 else ('收缩中' if da<3.7335238 else '前端入门')
            extra='保持连接' if k=='soft' else f"完全损伤单元  {d.get('broken',0):,}"
            detail=f'{stage}    ·    {steps:,} 步    ·    {extra}    ·    用时 {wall//3600:02d}:{wall//60%60:02d}:{wall%60:02d}'
            info.configure(text=d.get('reason',detail)[:150],fg=('#FF997D' if d.get('reason') else sub))
        app.after(950,refresh)
    app.update_idletasks()
    app.geometry(f'+{max(10,(app.winfo_screenwidth()-app.winfo_reqwidth())//2)}+{max(12,(app.winfo_screenheight()-app.winfo_reqheight())//3)}')
    app.minsize(app.winfo_reqwidth(),app.winfo_reqheight())
    app.resizable(True,False)
    refresh()
    app.update()
    app.lift()
    app.attributes('-topmost',True)
    app.after(1400,lambda:app.attributes('-topmost',False))
    if app.winfo_viewable():ready(event)
    app.mainloop()
if __name__=='__main__':
    root=Path(sys.argv[1])
    try:show(root,sys.argv[2] if len(sys.argv)>2 else '')
    except BaseException:
        (root/'window-error.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise
