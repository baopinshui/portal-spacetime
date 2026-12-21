from edges import *
from PIL import Image,ImageDraw,ImageFont
import subprocess,gzip,xml.etree.ElementTree as ET
av=Path('D:/Flowframes/FlowframesData/pkgs/av');names=[['侧后归位柔和减速','侧后收尾连续减速'],['侧后归位表盘稳定','侧后接续表盘稳定']]
paths=[[Path('剪辑/视频')/('第四节_时间机器_'+n+'.mp4') for n in row] for row in names]
p=json.loads((d/'poses.json').read_text());summary=[]
for ver,row in enumerate(paths):
 centers=[]
 for j,(start,end) in enumerate([(2193,2207),(0,29)]):
  cmd=[str(av/'ffmpeg.exe'),'-v','error','-ss',str(start/60),'-i',str(row[j]),'-frames:v',str(end-start),'-pix_fmt','gray','-f','rawvideo','-']
  frames=np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(-1,1080,1920)
  assert len(frames)==end-start
  for i,im in enumerate(frames):
   k=start+i+2207*j;cam=p[k-2140] if ver else poses[k]
   centers.append(outline(cam,im.astype('float32')).mean(0))
 a=np.array(centers);report(a);summary.append([float(max(np.maximum.accumulate(a[:,0])-a[:,0])),float(max(a[:,1]-np.minimum.accumulate(a[:,1])))])
print('encoded reverse travel',summary);assert max(summary[1])<1 and min(summary[0])>10
for i,k in enumerate([2193,2207,2211,2224]):
 im=Image.open(d/f'cue{i}.png').convert('RGB');ref=Image.open(d/'delivery'/f'f{k:04}.jpg')
 x,y=[np.array(z.resize((480,270)),float)[20:202,100:440] for z in (im,ref)];assert np.corrcoef(x.ravel(),y.ravel())[0,1]>.99
xml=ET.fromstring(gzip.open('剪辑/传送门.prproj','rb').read());linked={n.text for n in xml.iter('ActualMediaFilePath')};assert all(str(f.resolve()) in linked for f in paths[-1])
header=Image.new('RGB',(1440,44),'#181a1e');dr=ImageDraw.Draw(header);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
for x,label in [(14,'修改前'),(734,'修改后')]:dr.text((x,6),label,font=font,fill='white')
header.save(d/'labels.png')
cmd=[str(av/'ffmpeg.exe'),'-v','error','-n'];chains=[]
for r,row in enumerate(paths):
 for j,f in enumerate(row):
  cmd+=['-ss',str(2140/60 if j==0 else 0),'-i',str(f)]
  chains.append(f'[{2*r+j}:v]trim=end_frame={67 if j==0 else 76},setpts=PTS-STARTPTS,scale=720:404[x{r}{j}]')
 chains.append(f'[x{r}0][x{r}1]concat=n=2:v=1:a=0[a{r}]')
cmd+=['-loop','1','-framerate','60','-i',str(d/'labels.png')]
chains+=['[a0][a1]hstack[pair]','[4:v][pair]vstack=shortest=1[v]']
subprocess.run(cmd+['-filter_complex',';'.join(chains),'-map','[v]','-frames:v','143','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(d/'方块收尾前后对照.mp4')],check=True)
