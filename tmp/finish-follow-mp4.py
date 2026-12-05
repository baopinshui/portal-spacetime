from pathlib import Path
import subprocess,json,os,sys
root=Path.cwd()
parts=sorted((Path(sys.argv[1]) if len(sys.argv)>1 else root/'tmp/follow-complete-parts').glob('segment-*.mp4'))
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
probe=ff.with_name('ffprobe.exe')
def metadata(path):
 return json.loads(subprocess.check_output([str(probe),'-v','error','-show_entries','stream=width,height,codec_name,nb_frames,r_frame_rate,duration,pix_fmt','-of','json',str(path)]))['streams'][0]
counts=[]
for part in parts:
 m=metadata(part)
 assert (m['width'],m['height'],m['codec_name'],m['pix_fmt'])==(1920,1080,'h264','yuv420p')
 counts.append(int(m['nb_frames']))
assert len(parts)==10 and counts==[120]*9+[101],counts
listfile=parts[0].parent/'parts.ffconcat'
listfile.write_text('ffconcat version 1.0\n'+''.join(f"file '{p.name}'\nduration {n/60:.10f}\n" for p,n in zip(parts,counts)),encoding='ascii')
target=Path(sys.argv[2]) if len(sys.argv)>2 else root/'视频输出/静态相机跟拍_B门吞入_A门出射与碰撞.mp4'
temp=target.with_suffix('.partial.mp4')
subprocess.run([str(ff),'-v','error','-y','-f','concat','-safe','1','-i',str(listfile),'-map','0:v:0','-c','copy','-movflags','+faststart',str(temp)],check=True)
m=metadata(temp)
assert int(m['nb_frames'])==1181
frame_data=json.loads(subprocess.check_output([str(probe),'-v','error','-select_streams','v','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(temp)]))
ts=[float(frame['best_effort_timestamp_time']) for frame in frame_data['frames']]
assert len(ts)==1181 and max(abs(t-i/60) for i,t in enumerate(ts))<0.001,(len(ts),ts[:3],ts[-3:])
os.replace(temp,target)
print(json.dumps(dict(**m,size_bytes=target.stat().st_size,last_pts=ts[-1]),ensure_ascii=True))
