from pathlib import Path
import json,subprocess,hashlib,sys
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent;R=O.parent;D=R/'视频输出/新度规高精度'
M=json.loads((D/'manifest.json').read_text(encoding='utf8'));FF=next(Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
def run(args):subprocess.run([str(FF),'-v','error','-y',*map(str,args)],check=True)
titles={'rel_center':'相对论组','soft_center':'SI 软材料组','hard_center':'SI 硬材料组','rel_roll':'相对论滚转介质','si_soft_roll':'国际单位制软介质 · 滚转','si_hard_roll':'国际单位制硬介质 · 滚转','dust_rel_roll':'相对论尘埃 · 滚转','dust_si_roll':'低速尘埃 · 滚转','rel_flip_edge_far':'相对论翻转介质 · 向外偏移 1 m','dust_rel_flip':'相对论尘埃 · 翻转扫过','dust_si_flip':'国际单位制尘埃 · 翻转扫过'}
def segment(id,name,shots,overview=False):
    meta=json.loads((R/'examples/extended-results'/(name+'.metadata.json')).read_text(encoding='utf8'));dust=name.startswith('dust');roll='roll' in name
    lines=[titles[name]+(' · 双门全景' if overview else ' · 入射 / 出射'),'R=2 m；门边缘滚转速度 0.5 m/s' if roll else f"R=2 m；轴距 {meta['geometry']['radius']/2:g}R；门心速度 0.4 m/s",'初始边长 0.88 m；'+('无内力；应变色' if dust else '应力色')]
    if not dust:lines+=[('μ/ρ=4.5e6，μv/ρ=2.5e6' if 'hard' in name else 'μ/ρ=0.18，μv/ρ=0.10')+' m²/s²；τM=0.4 s']
    lines+=[f"c={meta['c']} m/s；Y=0 剖面"]
    for size in range(22,4,-1):
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
        if max(font.getlength(x) for x in lines)<=382:break
    label=Image.new('RGBA',(388,(size+7)*len(lines)+4));draw=ImageDraw.Draw(label)
    for k,line in enumerate(lines):draw.text((1,k*(size+7)),line,font=font,fill='white',stroke_width=1,stroke_fill=(0,0,0,170))
    lp=D/(id+'_label.png');label.save(lp);target=D/(id+'_segment.mp4')
    if target.exists() and all(target.stat().st_mtime>=(D/(shot+'.mp4')).stat().st_mtime for shot in shots):return target
    inputs=[]
    for shot in shots:inputs+=['-i',D/(shot+'.mp4')]
    filt='[0:v][1:v]overlay=24:24:format=auto[out]' if overview else '[0:v]crop=960:1080:480:0,setsar=1[l];[1:v]crop=960:1080:480:0,setsar=1[r];[l][r]hstack=inputs=2[p];[p][2:v]overlay=24:24:format=auto[out]'
    run([*inputs,'-i',lp,'-filter_complex',filt,'-map','[out]','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-r','60','-frames:v','600','-movflags','+faststart',target]);print('SEGMENT',id,flush=True);return target
only=next((int(a.split('=')[1]) for a in sys.argv if a.startswith('--only=')),None)
forty=[]
if only!=110:
    forty=[segment('40_00','rel_center',['00_rel_center_overview'],True)]
    for i,kind in enumerate(['rel','soft','hard'],1):forty.append(segment('40_'+str(i),kind+'_center',[kind+'_entry',kind+'_exit']))
long=[]
for s in M['segments110']:
    if only==40:break
    names=[x['id'] for x in M['shots'] if x['group']=='110' and x['id'].startswith(f"{s['index']:02}_")]
    long.append(segment('110_'+f"{s['index']:02}",s['name'],names,s['view']=='overview'))
reports=[]
for seconds,parts,label in [(40,forty,'双门同框与三组对照_新度规_40s'),(110,long,'滚转与翻转_介质与尘埃_新度规_110s')]:
    if only is not None and seconds!=only:continue
    concat=D/(str(seconds)+'_concat.txt');concat.write_text(''.join(f"file '{p.name}'\n" for p in parts),encoding='utf8')
    chapter_names=['双门同框 · 相对论组','相对论组 · 入射 / 出射','SI 软材料组 · 入射 / 出射','SI 硬材料组 · 入射 / 出射'] if seconds==40 else [titles[s['name']]+(' · 双门全景' if s['view']=='overview' else ' · 入射 / 出射') for s in M['segments110']]
    chapters=[';FFMETADATA1','title='+label]
    for k,title in enumerate(chapter_names):chapters+=['[CHAPTER]','TIMEBASE=1/1000',f'START={k*10000}',f'END={(k+1)*10000}','title='+title]
    chapterfile=D/(str(seconds)+'_chapters.txt');chapterfile.write_text('\n'.join(chapters)+'\n',encoding='utf8')
    final=D/(label+'.mp4');run(['-f','concat','-safe','0','-i',concat,'-f','ffmetadata','-i',chapterfile,'-map_metadata','1','-map_chapters','1','-c','copy','-movflags','+faststart',final])
    p=json.loads(subprocess.check_output([str(FF.with_name('ffprobe.exe')),'-v','error','-count_frames','-show_streams','-show_format','-of','json',str(final)]));v=p['streams'][0]
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'60/1',seconds*60)
    assert abs(float(p['format']['duration'])-seconds)<.002
    run(['-xerror','-i',final,'-f','null','-'])
    reports.append(dict(file=str(final),seconds=seconds,frames=seconds*60,fps=60,resolution=[1920,1080],fullDecode='passed',sha256=hashlib.sha256(final.read_bytes()).hexdigest()))
(D/'验证报告.json').write_text(json.dumps(dict(metric='common-motion-flat',a=.3,h=.6/3.141592653589793,source='rebuild-11/highres',optics='current application null geodesic shader and saved physical cameras',videos=reports),ensure_ascii=False,indent=2),encoding='utf8')
print('COMPLETE',json.dumps(reports,ensure_ascii=False),flush=True)
