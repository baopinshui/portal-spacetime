"""Extract actual encoded frames for framing and scalar-color review."""
import pathlib,subprocess,sys
from PIL import Image,ImageDraw
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'视频输出/滚转与翻转_十一段'
QA=OUT/'检查帧';QA.mkdir(exist_ok=True)
FF=next(pathlib.Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
for name in sys.argv[1:]:
    src=OUT/(name+'.mp4');sheet=Image.new('RGB',(960,580),'#202020');draw=ImageDraw.Draw(sheet)
    for k,t in enumerate([0,3,6,9.95]):
        p=QA/f'{name}_{k}.png'
        subprocess.run([str(FF),'-v','error','-y','-ss',str(t),'-i',str(src),'-frames:v','1','-vf','scale=480:270',str(p)],check=True)
        x,y=(k%2)*480,(k//2)*290
        sheet.paste(Image.open(p),(x,y+20));draw.text((x+5,y+3),f'{name} / {t:g}s',fill='white')
    target=QA/(name+'_contact.jpg');sheet.save(target,quality=94);print(target)
