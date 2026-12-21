"""Read-only live view of a single planar solve, independent of the worker."""
from pathlib import Path
import ctypes,sys,os,time,json,traceback
from worker import ready

def show(folder,event=''):
    try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:pass
    import tkinter as tk
    root=tk.Tk();root.title('Weyl 缩放门 · 二维钢材')
    bg='#101923';fg='#ebf3f8';muted='#a9bdd1';aqua='#62dfcd';gold='#ffc17b'
    root.configure(bg=bg);root.resizable(False,False)
    def row():
        r=tk.Frame(root,bg=bg);r.pack(fill='x',padx=20)
        return r
    def label(parent,title,size=10,color=fg,bold=False,**kw):
        return tk.Label(parent,text=title,anchor='w',font=('Microsoft YaHei UI',size,'bold' if bold else 'normal'),
                        fg=color,bg=bg,bd=0,padx=0,pady=0,**kw)
    h=row()
    label(h,'钢材穿门   /   二维平面应变',14,fg,True).pack(side='left',pady=(14,3))
    status=label(h,'正在初始化',11,aqua,True);status.pack(side='right',pady=(14,3))
    sub=label(row(),'256 × 256 格   ·   S235   ·   初速 3 m/s   ·   真实光速   ·   GPU 双精度',10,muted)
    sub.pack(anchor='w',pady=(0,12))
    pic=tk.Canvas(root,width=600,height=340,bd=0,highlightthickness=0,bg='#0c1620')
    pic.pack(padx=20)
    bgim=pic.create_image(0,0,anchor='nw')
    for x,name,color in [(284,'A',aqua),(316,'B',gold),(468,'终点',muted)]:
        pic.create_text(x,16,text=name,fill=color,font=('Microsoft YaHei UI',10,'bold'))
    pic.create_text(10,325,anchor='w',text='随体节点  ·  公共坐标  x ↑    s →',fill=muted,font=('Microsoft YaHei UI',9))
    row1=row()
    clock=label(row1,'',12,fg,True);clock.pack(side='left',pady=(10,6))
    rear=label(row1,'',10,gold);rear.pack(side='right',pady=(10,6))
    bar=tk.Canvas(root,width=600,height=7,bd=0,highlightthickness=0,bg='#344a60');bar.pack(padx=20)
    fill=bar.create_rectangle(0,0,0,7,fill=aqua,width=0)
    hint=label(row(),'原后缘越过 B 门出口 0.88 m 时停止',10,muted)
    hint.pack(anchor='w',pady=(6,4))
    info=label(row(),'',10,fg,wraplength=595,justify='left');info.pack(anchor='w',pady=(3,3))
    last=row()
    stats=label(last,'',9,muted);stats.pack(side='left',pady=(4,14))
    tk.Button(last,text='打开结果目录',command=lambda:os.startfile(folder),bg='#283a49',fg=fg,bd=0,
              padx=13,pady=5,font=('Microsoft YaHei UI',9)).pack(side='right',pady=(4,14))
    stamp=None
    def refresh():
        nonlocal stamp
        try:
            data=json.loads((folder/'progress.json').read_text(encoding='utf8'))
            if stamp!=data['last_update']:
                phase=data['phase']
                active=phase=='running'
                name={'running':'计算中','error':'运行中断','stopped':'已停算','complete':'已到终点'}.get(phase,'初始化')
                status.configure(text=name,fg=aqua if active or phase=='complete' else '#ff8b75')
                clock.configure(text='B 门钟   %.6f s'%data.get('t',0.))
                clearance=data.get('rear_clearance',-1.26)
                rear.configure(text='后缘距出口  %+.5f m    /    +0.88000 m'%clearance)
                bar.coords(fill,0,0,600*min(1.,max(0.,(clearance+1.26)/2.14)),7)
                stage=('进入前' if data.get('t',0)<.0666666 else '入口收缩') if data.get('tail_entry',-1)<0 else ('后缘在门内' if data.get('tail_exit',-1)<0 else '后缘已出门')
                hint.configure(text=data.get('reason') or stage+'    ·    原后缘全部越过 B 出口 0.88 m 时停止')
                info.configure(text='最大等效应力  %.2f MPa    ·    完全失效三角形  %s    ·    最大 ωΔt  %.3f'%(
                   data.get('max_stress_MPa',0.),format(data.get('broken',0),','),data.get('peak_phase',0.)))
                stats.configure(text='%s 步   ·   %s 步/秒   ·   关闭窗口不影响计算'%(
                   format(data.get('steps',0),','),round(data.get('step_rate',0))))
                if (folder/'nodes.ppm').exists():
                    im=tk.PhotoImage(file=str(folder/'nodes.ppm'),format='ppm')
                    pic.itemconfigure(bgim,image=im);pic.current=im
                stamp=data['last_update']
            if data['phase']=='running' and time.time()-stamp>90:status.configure(text='进度未更新',fg=gold)
        except (OSError,ValueError,KeyError,tk.TclError):pass
        root.after(950,refresh)
    refresh();root.update_idletasks()
    root.geometry('+%d+%d'%(max(0,(root.winfo_screenwidth()-root.winfo_reqwidth())//2),
                           max(0,(root.winfo_screenheight()-root.winfo_reqheight())//3)))
    root.update();root.lift()
    root.attributes('-topmost',True);root.after(1200,lambda:root.attributes('-topmost',False))
    if root.winfo_viewable():ready(event)
    root.mainloop()

if __name__=='__main__':
    folder=Path(sys.argv[1])
    try:show(folder,sys.argv[2] if len(sys.argv)>2 else '')
    except Exception:
        (folder/'window-error.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise
