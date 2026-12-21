from pathlib import Path
import json,shutil
d=Path(__file__).parent
backup=d/'prior-to-clock-repair'
backup.mkdir(exist_ok=False)
for name in ('trajectory.py','flight.py','flight.json','镜头衔接.md','finish.py','relink.jsx'):
    shutil.copyfile(d/name,backup/name)
def fix(name,repls):
    p=d/name
    s=(backup/name).read_text('utf-8-sig')
    for a,b in repls:
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8-sig' if p.suffix=='.jsx' else 'utf8')
fix('trajectory.py',[('T=cumulative(np.exp(K*(ca-f0)),watch)\ntotal=T[-1]','''# Match the HTML static observer: dt_room / d_tau = S.
observer_scale=np.exp(-K*(ca-f0))
room_elapsed=cumulative(observer_scale,watch)
# Preserve the existing shot timing for the choreographed chair poses.
# This parameter is private to the animation and never drives a clock.
pose_parameter=cumulative(np.exp(K*(ca-f0)),watch)
total=pose_parameter[-1]'''),('np.interp(t,T,watch)','np.interp(t,pose_parameter,watch)')])
fix('flight.py',[('    t=np.interp(tau,watch,T)','''    t=np.interp(tau,watch,pose_parameter)
    elapsed=np.interp(tau,watch,room_elapsed)+max(0,tau-watch[-1])*observer_scale[-1]'''),('77.06+release/60+t+max(0,(k-still)/30)','77.06+release/60+elapsed'),('from scipy.ndimage import gaussian_filter1d\n','')])
fix('finish.py',[("v1=media/(tag+'.mp4')","v1=media/(tag+'_走时修正.mp4')"),("tag+'_含侧标.mp4'","tag+'_走时修正_含侧标.mp4'")])
fix('relink.jsx',[('base=\'第八节_左甩椅子与顺时针绕行\'','base=\'第八节_左甩椅子与顺时针绕行_频移\''),("fresh=base+'_频移'+suffix[j]","fresh=base+'_走时修正'+suffix[j]"),('for(var j=0;j<2;j++)','for(var j=0;j<1;j++)'),('before-disk.prproj','before-clock-disk.prproj'),('before-live.prproj','before-clock-live.prproj')])
fix('镜头衔接.md',[('81.9347450076083 s，静止时每随身帧房间钟增加 1/120 s','85.47018111285637 s，静止时每随身帧房间钟增加 1/30 s'),('世界时由随身尺度反推','静态观察者按 dt/dτ = S 积分房间钟，椅子的编排节奏另行保留'),('V1 放画面','V1 放走时修正版画面')])