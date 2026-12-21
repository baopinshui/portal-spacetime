from pathlib import Path
import json,os,subprocess as sp

w=Path(__file__).resolve().parent
root=w.parents[1];previous=w.parent/'chapter-seven-tidal-paper'
start,end=121289,121682
name='第七节_白方块软化与气凝胶_环绕远景_14度.mp4'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))

def probe(file):
    streams=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-show_streams','-of','json',file]))['streams']
    v=next(s for s in streams if s['codec_type']=='video')
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,'60/1',end-start)

def prepare():
    rows=[[start,end,name,'',0]]
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    prior_relink=w.parent/'chapter-seven-thin-pair/relink-stress.jsx'
    script=prior_relink.read_text('utf-8-sig').replace(prior_relink.parent.name,w.name)
    script=script.replace('纯应力','14度').replace('应力着色修改前.prproj','14度机位修改前.prproj')
    (w/'relink.jsx').write_text(script,'utf-8-sig')
    script=(previous/'preview.jsx').read_text('utf-8-sig').replace(previous.name,w.name)
    script=script.replace('121289','121682').replace('120455','121289').replace('premiere-speed-form.mp4','premiere-14deg-review.mp4')
    (w/'preview.jsx').write_text(script,'utf-8-sig')
    count=end-start
    assert len(list((w/'frames').glob('f*.jpg')))==count
    sp.run([ff,'-loglevel','error','-y','-framerate','60','-i',w/'frames/f%04d.jpg','-frames:v',str(count),'-an',
            '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
            '-c:v','libx264','-crf','14','-preset','fast','-threads','6','-pix_fmt','yuv420p','-color_range','tv',
            '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',w/name],check=True)
    probe(w/name)
    media=root/'剪辑/视频'/name
    if not media.exists():os.link(w/name,media)
    assert os.path.samefile(w/name,media)

if __name__=='__main__':prepare()
