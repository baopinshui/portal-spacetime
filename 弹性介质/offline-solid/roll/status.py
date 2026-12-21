import pathlib,json
HERE=pathlib.Path(__file__).resolve().parent
for kind,label in [('rel','相对论滚转'),('soft','SI 软材料滚转')]:
    root=HERE/kind/'results/production_n48';p=root/'summary.json';done=p.exists()
    if not done:p=root/'progress.json'
    if not p.exists():print(label+'：排队');continue
    try:
        s=json.loads(p.read_text())
        rms=s.get('nonrigid_v_rms')
        residual=f'残余速度 RMS={rms:.3g} m/s' if rms is not None else '穿越阶段，尚未评估末态振动'
        print(f"{label}：{'完成' if done else '计算中'}，τ={s['t']:.1f} s，{residual}，已用时 {s['wall_seconds']/60:.1f} min")
    except (ValueError,KeyError):print(label+'：正在更新检查点')
for p in [HERE/'rel/production_n48.log',HERE/'soft/production_n48.log',HERE/'finish_chain.log']:
    if p.exists() and 'Traceback (most recent call last)' in p.read_text(errors='replace'):print('FAIL '+str(p))
if (HERE/'REPORT.txt').exists():print('REPORT_READY')
