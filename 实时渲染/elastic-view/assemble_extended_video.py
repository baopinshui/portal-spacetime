"""Center-crop paired views, annotate, and join eleven 10 s / 60 fps segments."""
import json,pathlib,subprocess
from PIL import Image,ImageDraw,ImageFont
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/'视频输出/滚转与翻转_十一段'
manifest=json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
FF=next(pathlib.Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
def run(args):subprocess.run([str(FF),'-v','error','-y',*map(str,args)],check=True)
def probe(p):return json.loads(subprocess.check_output([str(FF.with_name('ffprobe.exe')),'-v','error','-count_frames','-show_streams','-show_format','-of','json',str(p)]))
labels=[];outputs=[]
titles={'rel_roll':'相对论滚转介质','si_soft_roll':'国际单位制软介质 · 滚转','si_hard_roll':'国际单位制硬介质 · 滚转','dust_rel_roll':'相对论尘埃 · 滚转','dust_si_roll':'低速尘埃 · 滚转','rel_flip_edge_far':'相对论翻转介质 · 向外偏移 1 m','dust_rel_flip':'相对论尘埃 · 翻转扫过','dust_si_flip':'国际单位制尘埃 · 翻转扫过'}
for segment in manifest['segments']:
 i,name,view=segment['index'],segment['name'],segment['view'];dust=name.startswith('dust');roll='roll' in name
 meta=json.loads((ROOT/'examples/extended-results'/(name+'.metadata.json')).read_text(encoding='utf8'))
 lines=[titles[name]+(' · 双门全景' if view=='overview' else ' · 入射 / 出射')]
 lines+=['R=2 m；门边缘滚转速度 0.5 m/s' if roll else f"R=2 m；轴距 {meta['geometry']['radius']/2:g}R；门心速度 0.4 m/s"]
 lines+=['初始边长 0.88 m；'+('无内力；应变色' if dust else '应力色')]
 if not dust:
  mu,muv=('4.5e6','2.5e6') if 'hard' in name else ('0.18','0.10')
  lines+=[f'μ/ρ={mu}，μv/ρ={muv} m²/s²；τM=0.4 s']
 lines += [f"c={meta['c']} m/s；Y=0 剖面"]
 for size in range(22,4,-1):
  font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
  widths=[font.getlength(s) for s in lines]
  if max(widths)<=382:break
 label=Image.new('RGBA',(388,(size+7)*len(lines)+4));draw=ImageDraw.Draw(label)
 for k,s in enumerate(lines):draw.text((1,k*(size+7)),s,font=font,fill='white',stroke_width=1,stroke_fill=(0,0,0,170))
 lp=OUT/f'{i:02}_label.png';label.save(lp);labels.append(dict(segment=i,lines=lines,fontSize=size,maxWidth=max(widths)))
 target=OUT/f'{i:02}_segment.mp4';outputs.append(target)
 if target.exists():continue
 shots=[s for s in manifest['shots'] if s['segment']==i]
 inputs=[]
 for s in shots:inputs+=['-i',OUT/(s['id']+'.mp4')]
 if view=='overview':filt='[0:v][1:v]overlay=24:24:format=auto[out]'
 else:filt='[0:v]crop=960:1080:480:0,setsar=1[l];[1:v]crop=960:1080:480:0,setsar=1[r];[l][r]hstack=inputs=2[p];[p][2:v]overlay=24:24:format=auto[out]'
 run([*inputs,'-i',lp,'-filter_complex',filt,'-map','[out]','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-r','60','-frames:v','600','-movflags','+faststart',target])
 print('SEGMENT',i,flush=True)
(OUT/'concat.txt').write_text(''.join(f"file '{p.name}'\n" for p in outputs),encoding='utf8')
final=OUT/'滚转与翻转_介质与尘埃_110s.mp4'
chapters=[';FFMETADATA1','title=滚转与翻转：连续介质与尘埃']
for s in manifest['segments']:
 i=s['index'];title=titles[s['name']]+(' · 双门全景' if s['view']=='overview' else ' · 入射 / 出射')
 chapters+=['[CHAPTER]','TIMEBASE=1/1000',f'START={(i-1)*10000}',f'END={i*10000}',f'title={i:02} {title}']
(OUT/'chapters.txt').write_text('\n'.join(chapters)+'\n',encoding='utf8')
run(['-f','concat','-safe','0','-i',OUT/'concat.txt','-f','ffmetadata','-i',OUT/'chapters.txt','-map_metadata','1','-map_chapters','1','-c','copy','-movflags','+faststart',final])
reports=[]
for path in [*outputs,final]:
 p=probe(path);s=p['streams'][0];frames=6600 if path==final else 600
 assert (s['width'],s['height'],s['r_frame_rate'],int(s['nb_read_frames']))==(1920,1080,'60/1',frames)
 assert abs(float(p['format']['duration'])-frames/60)<.002
 reports.append(dict(file=path.name,frames=frames,duration=float(p['format']['duration'])))
run(['-xerror','-i',final,'-f','null','-'])
(OUT/'验证报告.json').write_text(json.dumps(dict(videos=reports,labels=labels,fullDecode='passed',optics='current v3.3 null-geodesic shader, retarded intersections, Doppler and brightness enabled',physicalColors='stress/strain bypass relativistic color/intensity',source='examples/extended-results'),ensure_ascii=False,indent=2),encoding='utf8')
print('FINAL',final,flush=True)
