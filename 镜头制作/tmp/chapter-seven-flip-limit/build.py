from pathlib import Path
from film import w,old,total,push,base
from graphics import ff,hud
import json,os,subprocess as sp,sys
ranges=[0,291,582,899,total]
media=w.parents[1]/'剪辑/视频'
names=['滚转三屏展开至偏心翻转','翻转门面压强与薄层极限','跟随棋盘块穿越零厚翻转门','翻转门曲率法向积分与通过时间']
def file(i,alpha):return '第七节_'+names[i]+('_公式与场景参数.mov' if alpha else '.mp4')
def verify(path,n,alpha):
    meta=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-show_streams','-of','json',path]))['streams'][0]
    assert (meta['width'],meta['height'],meta['avg_frame_rate'],int(meta['nb_frames']))==(1920,1080,'60/1',n),meta
    assert not alpha or meta['pix_fmt']=='argb'
def make(alpha):
    for i,(lo,hi) in enumerate(zip(ranges,ranges[1:])):
        name=file(i,alpha);dest=w/name
        if alpha:
            with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-s','1920x1080','-r','60','-pix_fmt','rgba','-i','-','-an','-vf','setsar=1','-c:v','qtrle','-pix_fmt','argb','-threads','2','-movflags','+faststart',dest],stdin=sp.PIPE) as p:
                for k in range(lo,hi):p.stdin.write(hud(k).tobytes())
                p.stdin.close();assert p.wait()==0
        else:
            ins=['-i',w/'scene.mp4']
            filt=f'[0:v]trim=start_frame={lo}:end_frame={hi},setpts=PTS-STARTPTS,setsar=1[mid]'
            out='mid'
            if i==0:
                x='min(t*60/55,1)';s=f'640*pow({x},3)*(10-15*{x}+6*pow({x},2))'
                for j,(side,pos,edge) in enumerate([('rel_roll','-'+s,'iw-2'),('si_hard_roll','1280+'+s,'0')]):
                    ins+=['-i',old/(side+'.mp4')]
                    filt+=f';[{j+1}:v]setsar=1,drawbox=x={edge}:y=0:w=2:h=ih:c=0xe4e4e4:t=fill[p{j}];[{out}][p{j}]overlay=x=\'{pos}\':y=0:repeatlast=0:eof_action=pass[r{j}]'
                    out=f'r{j}'
            sp.run([ff,'-v','error','-y',*ins,'-filter_complex',filt,'-map','['+out+']','-an','-c:v','libx264','-crf','14','-preset','fast','-threads','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',dest],check=True)
        verify(dest,hi-lo,alpha)
        if not (media/name).exists():os.link(dest,media/name)
        assert os.path.samefile(dest,media/name)
        print('Ready',name,hi-lo,flush=True)
def manifest():
    prior=json.loads((old/'edits.json').read_text('utf8'))
    rows=[r+[file(j//2,r[0])] for j,r in enumerate(prior)]
    (w/'media.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':
    if sys.argv[1]=='names':manifest()
    else:make(sys.argv[1]=='hud')
