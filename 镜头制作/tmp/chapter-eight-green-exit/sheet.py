from PIL import Image,ImageDraw
from pathlib import Path
import sys
def sheet(files,w,cols,name):
 h=w*9//16
 out=Image.new('RGB',(w*cols,h*((len(files)+cols-1)//cols)))
 draw=ImageDraw.Draw(out)
 for j,f in enumerate(files):
    pos=(j%cols*w,j//cols*h)
    p=Image.open(f).convert('RGB')
    out.paste(p.resize((w,h),Image.Resampling.LANCZOS),pos)
    draw.text((pos[0]+4,pos[1]+4),str(f.stem),stroke_fill='black',stroke_width=2,fill='white')
 out.save(name,quality=93)
if __name__=='__main__':
 files=sorted(Path(sys.argv[1]).glob('*.png')) if len(sys.argv)==2 else [Path(sys.argv[1])/(s.zfill(3)+'.png') for s in sys.argv[2].split(',')]
 sheet(files,340,4,'sheet.jpg')
