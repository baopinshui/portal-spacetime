from pathlib import Path
import subprocess,os
from PIL import Image, ImageDraw
from io import BytesIO
stage=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
frames=[0,228,306,600,930,1050,1128,1172,1180]
select='+'.join(f'eq(n,{n})' for n in frames)
raw=subprocess.check_output([str(ff),'-v','error','-xerror','-i',str(stage/'verified.mp4'),'-vf',f"select='{select}',scale=320:180",'-fps_mode','passthrough','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
size=320*180*3
assert len(raw)==len(frames)*size
sheet=Image.new('RGB',(960,594)); draw=ImageDraw.Draw(sheet)
for i,n in enumerate(frames):
 x,y=i%3*320,i//3*198
 im=Image.frombytes('RGB',(320,180),raw[size*i:size*(i+1)])
 assert max(im.convert('L').getextrema())>128
 sheet.paste(im,(x,y));draw.text((x+4,y+180),f'{n/60:.2f} s',fill='white')
sheet.save(stage/'sheet.jpg',quality=93)
