"""Convert six rendered views, center-crop, pair, label, and concatenate at 60 fps."""
import pathlib,subprocess,json,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=pathlib.Path(next((s.split('=',1)[1] for s in sys.argv if s.startswith('--output-dir=')),str(ROOT/'视频输出'/'中心扫过三组')))
FF=next(pathlib.Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
FP=FF.with_name('ffprobe.exe')
def run(args):
 subprocess.run([str(FF),'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True,cwd=OUT)
def probe(path):
 return json.loads(subprocess.check_output([str(FP),'-v','error','-count_frames','-show_streams','-show_format','-of','json',str(path)]))
specs=[('rel','相对论组','0.18','0.10','1'),('soft','SI 软材料组','0.18','0.10','299792458'),('hard','SI 硬材料组','4500000','2500000','299792458')]
reports=[]
if '--labels-only' not in __import__('sys').argv:
 # Complete all six MP4 conversions before cropping any of them.
 for case,*_ in specs:
  for view in ['entry','exit']:
   source=OUT/f'{case}_{view}.webm';target=OUT/f'{case}_{view}.mp4'
   run(['-i',source,'-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-r','60','-frames:v','600','-movflags','+faststart',target])
   print('CONVERTED',case,view,flush=True)
for case,title,mu,eta,light in specs:
 lines=['绕距门心1.5R的轴旋转（R=2 m），门心速度0.4 m/s',f'方块边长0.88 m；剪切模量/ρ={mu} m²/s²',f'黏度/ρ={eta} m²/s；松弛时间0.40 s',f'光速 c={light} m/s']
 for size in range(24,5,-1):
  font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
  widths=[font.getlength(s) for s in lines]
  if max(widths)<=382:break
 lineheight=size+7;label=Image.new('RGBA',(388,lineheight*len(lines)+4));draw=ImageDraw.Draw(label)
 for i,s in enumerate(lines):draw.text((1,i*lineheight),s,font=font,fill='white',stroke_width=1,stroke_fill=(0,0,0,150))
 label.save(OUT/f'{case}_label.png')
 reports.append({'case':case,'title':title,'lines':lines,'fontSize':size,'maximumLineWidth':max(widths),'maximumAllowedWidth':384})
 if '--labels-only' in __import__('sys').argv:continue
 for view in ['entry','exit']:
  reports[-1][view]=probe(OUT/f'{case}_{view}.mp4')
 run(['-i',OUT/f'{case}_entry.mp4','-i',OUT/f'{case}_exit.mp4','-i',OUT/f'{case}_label.png','-filter_complex','[0:v]crop=960:1080:480:0,setsar=1[l];[1:v]crop=960:1080:480:0,setsar=1[r];[l][r]hstack=inputs=2[p];[p][2:v]overlay=x=24:y=24:format=auto[out]','-map','[out]','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-r','60','-frames:v','600','-movflags','+faststart',OUT/f'{case}_paired.mp4'])
 reports[-1]['paired']=probe(OUT/f'{case}_paired.mp4')
 print('ASSEMBLED',case,flush=True)
if '--labels-only' not in __import__('sys').argv:
 (OUT/'concat.txt').write_text(''.join(f"file '{case}_paired.mp4'\n" for case,*_ in specs),encoding='utf8')
 final=OUT/'中心扫过_三组对照_30s.mp4'
 run(['-f','concat','-safe','0','-i',OUT/'concat.txt','-c','copy','-movflags','+faststart',final])
 result=probe(final);v=result['streams'][0]
 assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'60/1',1800)
 assert abs(float(result['format']['duration'])-30)<.001
 for r in reports:
  for key in ['entry','exit','paired']:
   v=r[key]['streams'][0];assert int(v['nb_read_frames'])==600;assert abs(float(r[key]['format']['duration'])-10)<.001
 (OUT/'验证报告.json').write_text(json.dumps({'final':result,'segments':reports},ensure_ascii=False,indent=2),encoding='utf8')
 print('FINAL',final,flush=True)
else:(OUT/'文字尺寸.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf8')
