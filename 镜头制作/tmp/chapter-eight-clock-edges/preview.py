from deliver import *
def getlines():
 sys.path.insert(0,str(here.parent/'chapter-six-intuition'))
 os.chdir(here.parents[1])
 from captions import captions
 lines=[(a-first,b-first,t) for a,b,t in captions(here.parent/'chapter-eight-clock-test/initial-live.prproj') if first<=a<first+cuts[-1]]
 os.chdir(here)
 assert [(a,b) for a,b,t in lines]==list(zip(cuts,cuts[1:]))
 return lines
def make(partial=False):
 lines=getlines()
 result=scratch/('look.mp4' if partial else 'preview.mp4')
 num=2 if partial else 7
 args=ffargs()+['-filter_complex_threads','4']
 for u in (False,True):
  name=scratch/('mask.ffconcat' if u else 'picture.ffconcat')
  name.write_text('ffconcat version 1.0\n'+''.join("file '%s'\n"%safe(target(i,u) if u or i>=3 else staged(i,False)) for i in range(num)),encoding='utf8')
  args+=['-threads','3','-f','concat','-safe','0','-i',name]
 filters=['[0:v][1:v]overlay=format=yuv420:shortest=1']
 for i,(a,b,t) in enumerate(lines[:num]):
  filters.append("drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,a,b-1))
 filters.append('scale=1280:720:flags=lanczos,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
 n=4 if partial else cuts[-1]
 args+=['-filter_complex',','.join(filters),'-frames:v',str(n),'-an','-c:v','libx264','-crf','15','-threads','5','-preset','veryfast','-g','60','-movflags','+faststart',result]
 sp.run(args,check=True)
 s,=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_streams','-count_frames',result]))['streams']
 print(result,s['nb_read_frames'],s['avg_frame_rate'],result.stat().st_size)
 assert int(s['nb_read_frames'])==n and s['avg_frame_rate']=='60/1'
 if partial:
  sp.run(ffargs()+['-i',result,'-frames:v','1','-vf','scale=768:-2','-q:v','2','caption.jpg'],check=True)
 else:
  export=here.parents[1]/'视频输出/第八节_时钟实验_门内渐显与方块正穿_朝向连续.mp4'
  assert not export.exists()
  shutil.copy2(result,export)
if __name__=='__main__':make('part' in sys.argv)


