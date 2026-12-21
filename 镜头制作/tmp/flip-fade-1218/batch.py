from impact import *
import time,re,shutil,traceback
sys.path.insert(0,str(w.parent/'chapter-eight-title'))
import recap as rec
ff=rec.ff;fp=ff.with_name('ffprobe.exe')
rows=read()
stage=w/'spectral';stage.mkdir(exist_ok=True)
media=root/'剪辑'/'视频'
def output(j):return stage/f'{j}.mp4'
def verify(p,n):
 meta=json.loads(sp.check_output([fp,'-v','error','-show_entries','stream=codec_name,width,height,avg_frame_rate,color_space,nb_frames,pix_fmt,start_time','-of','json',p]))['streams']
 assert len(meta)==1,(p,meta)
 s=meta[0]
 assert (s['codec_name'],s['width'],s['height'],s['avg_frame_rate'],s['color_space'],int(s['nb_frames']),s['pix_fmt'],float(s['start_time']))==('h264',1920,1080,'60/1','bt709',n,'yuv420p',0.),(p,n,s)
def encoder(p,kind='png',crf=11):
 return list(map(str,[ff,'-v','error','-nostdin','-y','-xerror','-threads','3',*(['-f','image2pipe','-vcodec','png'] if kind=='png' else ['-f','rawvideo','-pix_fmt',kind,'-s','1920x1080']),'-framerate','60','-i','pipe:0','-an','-filter_threads','2','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p','-c:v','libx264','-preset','fast','-threads','6','-crf',crf,'-g','60','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',p]))
def done(j):
 f=output(j)
 if f.is_file():verify(f,rows[j][2]-rows[j][1]);return True
 return False
def finish(j):
 p=stage/f'{j}.part.mp4';verify(p,rows[j][2]-rows[j][1]);p.rename(output(j))
 print('DONE',j,rows[j][2]-rows[j][1],time.ctime(),flush=True)
def space(mb=450):
 assert shutil.disk_usage(w).free>mb*10**6
def flip(j):
 if done(j):return
 space()
 n=['local-choice','rim-speed/axial','rim-split','horizon-flight','horizon-blur','blue-end'][j-422]
 h,c=('master','master') if j==427 else ('scene','render')
 d=w.parent/('chapter-six-'+n)
 folder=stage/f'shot{j}';folder.mkdir(exist_ok=True)
 old=(d/(h+'.html')).read_text('utf8')
 src=old[old.rindex('(()=>{window.beginCompound='):old.rindex('syncParameters();syncCameraUI();initialize();')]
 src=src.replace("film.toDataURL('image/jpeg',.977)","film.toDataURL('image/png')").replace('window.compoundFrame=k=>{','window.compoundFrame=(k,debug=0)=>{settings.debug=debug;settings.shiftTraceEnabled=true;settings.shiftTraceLimit=4096;')
 assert src.count('window.compoundFrame=(k,debug=0)')==1
 marker='if(!pocketMode)syncParameters();syncCameraUI();initialize();'
 funcs={}
 exec((w/'inner.py').read_text('utf8').split('for n,h,c,k,t in reversed(shots):')[0],funcs)
 s=re.sub(r'<script id="[^"]+" [^>]+>.*?</script>',funcs['modify'],live,flags=re.S).replace(marker,src+'\n'+marker)
 assert 'mix(spectral,hue' not in s
 (folder/(h+'.html')).write_text(s,'utf8')
 v,a,b,offset,*_=rows[j]
 ctrl=(d/(c+'.cjs')).read_text('utf8')
 ctrl=ctrl[:ctrl.index('const option=process.argv.find')]+'''
 const args='''+json.dumps(encoder(stage/f'{j}.part.mp4'))+''';
 enc=spawn(args[0],args.slice(1),{windowsHide:true,stdio:['pipe','ignore','inherit']});
 const finished=once(enc,'exit'),t=Date.now(),first='''+str(offset)+''',last=first+'''+str(b-a)+''';
 for(let k=first;k<last;k++){
   const buf=Buffer.from(await ev('compoundFrame('+k+')'),'base64');
   if(!enc.stdin.write(buf))await once(enc.stdin,'drain');
   if((k-first)%60===0||[576,814,1277,last-1,first+1].includes(k)){
     console.log('''+str(j)+''',k-first+1,last-first,(Date.now()-t)*.001);
     const file=path.join(out,'sample'+k);
     fs.writeFileSync(file+'.png',buf);
     fs.writeFileSync(file+'-status.png',Buffer.from(await ev('compoundFrame('+k+',5)'),'base64'));
   }
 }
 enc.stdin.end();if((await finished)[0]!==0)throw Error('encoding failed');enc=null;ws.close();
 }finally{chrome.kill();enc?.kill()}
 })().catch(e=>{console.error(e);process.exit(1)});'''
 (folder/'run.cjs').write_text(ctrl,'utf8')
 sp.run(['node','run.cjs','proof','--yaw=-52'],cwd=folder,check=True,timeout=1800)
 for f in sorted((folder/'proof').glob('*-status.png')):
    r=cv2.imread(str(f))[:,:,2];print(j,f.name,'status',np.bincount(r.ravel(),minlength=5)[:5].tolist(),flush=True)
 if j in [424,427]:
    k={424:576,427:814}[j]
    aa=cv2.imread(str(folder/'proof'/f'sample{k}.png'));bb=cv2.imread(str(w/('new-'+n)/'pinkProbe/768-4096-3.png'))
    print('SAMPLE',j,cv2.absdiff(aa,bb).mean(),cv2.absdiff(aa,bb).max(),flush=True)
    assert cv2.absdiff(aa,bb).mean()<.1
 finish(j)
if __name__=='__main__':
 for j in (list(map(int,sys.argv[1:])) or [424,427,422,423,425,426]):
    try:flip(j)
    except Exception:traceback.print_exc()
