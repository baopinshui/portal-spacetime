from pathlib import Path
import json,os,subprocess as sp,sys
from prepare import w,base,total,push
from overlay import hud,ff

cuts=[0,291,582,899,total]
names=['三屏展开与门面张量','门框门面曲率与薄层极限','跟随示踪方块穿门','固有时与曲率法向积分']
media=w.parents[1]/'剪辑/视频'
def filename(i,alpha):
    return '第七节_'+names[i]+('_场景参数与公式.mov' if alpha else '.mp4')
def publish(i,alpha):
    name=filename(i,alpha);src=w/name;dst=media/name
    if dst.exists():assert os.path.samefile(src,dst),dst
    else:os.link(src,dst)
def verify(i,alpha):
    p=w/filename(i,alpha)
    info=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-count_frames','-select_streams','v:0','-show_streams','-of','json',p]))['streams'][0]
    assert (info['width'],info['height'],info['avg_frame_rate'],int(info['nb_read_frames']))==(1920,1080,'60/1',cuts[i+1]-cuts[i]),(p,info)
    if alpha:assert info['pix_fmt']=='argb'
def overlays():
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        p=w/filename(i,True)
        with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-s','1920x1080','-r','60','-pix_fmt','rgba','-i','-',
            '-an','-vf','setsar=1','-c:v','qtrle','-pix_fmt','argb','-threads','2','-movflags','+faststart',p],stdin=sp.PIPE) as proc:
            for k in range(a,b):proc.stdin.write(hud(k).tobytes())
            proc.stdin.close();assert proc.wait()==0
        verify(i,True);publish(i,True);print('HUD',a,b,flush=True)
def footage():
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        inputs=[];filters=[];parts=[]
        def add(file):
            idx=len(inputs)//2;inputs.extend(['-i',w/(file+'.mp4')]);return idx
        for begin,end,file,idx0 in [(0,88,'main',0),(88,622,'field-pass',1),(622,total,'main',622)]:
            lo,hi=max(a,begin),min(b,end)
            if lo>=hi:continue
            row=add(file);tag='p'+str(row);parts.append('['+tag+']')
            filters.append(f'[{row}:v]trim=start_frame={idx0+lo-begin}:end_frame={idx0+hi-begin},setpts=PTS-STARTPTS,setsar=1[{tag}]')
        filters.append(''.join(parts)+(f'concat=n={len(parts)}:v=1:a=0' if len(parts)>1 else 'null')+'[scene]')
        out='scene'
        if i==0:
            x='min(t*60/55,1)';s=f'640*pow({x},3)*(10-15*{x}+6*pow({x},2))'
            for file,pos,edge,name in [('rel_roll','-'+s,'iw-2','l'),('si_hard_roll','1280+'+s,'0','r')]:
                row=add(file)
                filters.append(f'[{row}:v]setsar=1,drawbox=x={edge}:y=0:w=2:h=ih:c=0xe4e4e4:t=fill[{name}]')
                filters.append(f"[{out}][{name}]overlay=x='{pos}':y=0:eof_action=pass:repeatlast=0[{name}out]")
                out=name+'out'
        p=w/filename(i,False)
        sp.run([ff,'-v','error','-y',*inputs,'-filter_complex',';'.join(filters),'-map','['+out+']','-an','-r','60','-frames:v',str(b-a),
            '-c:v','libx264','-crf','14','-preset','fast','-threads','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',p],check=True)
        verify(i,False);publish(i,False);print('Video',a,b,flush=True)
def edits():
    result=[]
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        for track in (0,1):
            assert (media/filename(i,track)).is_file()
            result.append([track,base+a,base+b,filename(i,track)])
    (w/'edits.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
if __name__=='__main__':{'hud':overlays,'video':footage,'edits':edits}[sys.argv[1]]()
