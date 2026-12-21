from pathlib import Path
import subprocess as sp, os, json, re
w=Path(__file__).resolve().parent
tools=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffprobe.exe')).parent
presetdir=Path(os.environ['TEMP'])/'portal_fivefold_export'
preset=presetdir/'chapter-transition-reel.epr'
base=(presetdir/'cap.epr').read_bytes().replace(b'<DoAudio>true</DoAudio>',b'<DoAudio>false</DoAudio>')
for key,val in [('ADBEVideoTargetBitrate','32.'),('ADBEVideoMaxBitrate','48.')]:
 pattern=b'(<ParamIdentifier>'+key.encode()+b'</ParamIdentifier>(?:(?!</ExporterParam>)[\\s\\S])*?<ParamValue>)[^<]*(</ParamValue>)'
 base,n=re.subn(pattern,lambda m:m[1]+val.encode()+m[2],base,count=1)
 assert n==1
preset.write_bytes(base)
cuts=[(3436,3657),(16249,16546),(27982,28353),(38363,39208),(59651,60144),(77821,78214),(107826,108571)]
def probe(file):
 return json.loads(sp.check_output([tools/'ffprobe.exe','-v','error','-show_streams','-of','json',file]))['streams']
files=[]
for i,(a,b) in enumerate(cuts,1):
 dest=w/f'chapter-{i}.mp4'
 jsx=w/f'export-{i}.jsx'
 quote=lambda p:json.dumps(p.as_posix(),ensure_ascii=False)
 jsx.write_text("""(function(){
 var s=app.project.activeSequence;
 if(!s || s.name!='传送门' || app.project.path!=File('D:/传送门/剪辑/传送门.prproj').fsName || Number(s.timebase)!=4233600000)throw Error('sequence mismatch');
 var entry=Number(s.getInPoint()),exit=Number(s.getOutPoint());
 try{
 s.setInPoint(%d/60);s.setOutPoint(%d/60);
 if(Math.abs(s.getInPoint()*60-%d)>.01 || Math.abs(s.getOutPoint()*60-%d)>.01)throw Error('range mismatch');
 return s.exportAsMediaDirect(File(%s).fsName,File(%s).fsName,1);
 }finally{s.setInPoint(entry);s.setOutPoint(exit);}
 })()"""%(a,b,a,b,quote(dest),quote(preset)),encoding='utf8')
 if not dest.exists():
  cmd=['node',Path(os.environ['TEMP'])/'portal_glitch_2406/render-long.cjs',jsx]
  out=sp.run(cmd,stdout=sp.PIPE,stderr=sp.PIPE,timeout=510)
  print(i,a,b,out.stdout.decode('utf8','replace')[:420],flush=True)
  if out.returncode or b'No Error' not in out.stdout:raise RuntimeError(out.stderr.decode('utf8','replace'))
 z=probe(dest);v=z[0]
 assert len(z)==1 and (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,'60/1',b-a),(dest,[(s['codec_name'],s.get('nb_frames'),s.get('avg_frame_rate')) for s in z])
 files.append(dest)
 print('validated',i,v['nb_frames'],flush=True)
listing=w/'cuts.ffconcat'
total=0
lines=['ffconcat version 1.0']
for p,(a,b) in zip(files,cuts):
 us=round((total+b-a)*1e6/60)-round(total*1e6/60)
 lines.extend([f"file '{p.name}'",f'duration {us/1e6:.6f}'])
 total+=b-a
listing.write_text('\n'.join(lines)+'\n',encoding='ascii')
stage=w/'full-reel.mp4'
sp.run([tools/'ffmpeg.exe','-v','error','-y','-f','concat','-safe','0','-i',listing,'-map','0:v:0','-c','copy','-an','-video_track_timescale','60000','-movflags','+faststart',stage],check=True)
stream=probe(stage)[0]
assert int(stream['nb_frames'])==total and stream['r_frame_rate']==stream['avg_frame_rate']=='60/1',(stream,total)
timing=json.loads(sp.check_output([tools/'ffprobe.exe','-v','error','-show_entries','packet=pts,duration','-of','json',stage]))['packets']
assert sorted((int(p['pts']),int(p['duration'])) for p in timing)==[(n*1000,1000) for n in range(total)]
sp.run([tools/'ffmpeg.exe','-v','error','-xerror','-i',stage,'-f','null','-'],check=True)
target=w.parents[1]/'视频输出'/'传送门_节前转场合集.mp4'
if target.exists():raise FileExistsError(target)
stage.rename(target)
print('DELIVERED',target,total,stream['duration'],target.stat().st_size,flush=True)
