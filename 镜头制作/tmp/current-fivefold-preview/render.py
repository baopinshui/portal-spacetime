from pathlib import Path
import os, subprocess as sp, json, math, time
w=Path(__file__).resolve().parent
bin=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffprobe.exe'))
runner=Path(os.environ['TEMP'])/'portal_glitch_2406/render-long.cjs'
preset=Path(os.environ['TEMP'])/'portal_fivefold_export/fast.epr'
step=10800
end=112166
def video(f):
 return json.loads(sp.check_output([bin,'-v','error','-select_streams','v:0','-show_streams','-of','json',f]))['streams'][0]
for j,a in enumerate(range(0,end,step)):
 b=min(end,a+step)
 file=w/f'part-{j:02d}.mp4'
 temp=w/'rendering.mp4'
 if file.is_file() and abs(int(video(file)['nb_frames'])-(b-a)/5)<1:continue
 quote=lambda path: json.dumps(path.as_posix(),ensure_ascii=False)
 script=f"""(function(){{
 var s=app.project.activeSequence,oldIn=Number(s.getInPoint()),oldOut=Number(s.getOutPoint());
 if(!s||s.name!=='传送门'||s.timebase!=4233600000)throw Error('序列不符');
 try{{
  s.setInPoint({a}/60);s.setOutPoint({b}/60);
  if(Math.abs(Number(s.getInPoint())*60-{a})>.01 || Math.abs(Number(s.getOutPoint())*60-{b})>.01)throw Error('出入点不符');
  return s.exportAsMediaDirect(File({quote(temp)}).fsName,File({quote(preset)}).fsName,1);
 }}finally{{s.setInPoint(oldIn);s.setOutPoint(oldOut);}}
 }})()"""
 jsx=w/'render-part.jsx';jsx.write_text(script,encoding='utf8')
 start=time.time()
 print(f'begin {j+1}/11 source frames {a}..{b}',flush=True)
 r=sp.run(['node',runner,jsx],capture_output=True,timeout=490)
 output=r.stdout.decode('utf8',errors='replace')
 if r.returncode or 'No Error' not in output:raise RuntimeError((output,r.stderr[-1000:]))
 stream=video(temp)
 assert stream['width']==1920 and stream['height']==1080 and stream['r_frame_rate']=='12/1' and abs(int(stream['nb_frames'])-(b-a)/5)<1,(j,stream)
 os.replace(temp,file)
 print('done',j+1,stream['nb_frames'],file.stat().st_size,round(time.time()-start,1),flush=True)
