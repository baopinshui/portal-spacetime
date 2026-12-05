from PIL import Image,ImageDraw,ImageOps
from pathlib import Path
p=Path('tmp/clock-anime-reference')
for f in p.glob('*.gif'):
 im=Image.open(f);frames=[];t=0;times=[]
 for i in range(im.n_frames):
  im.seek(i);times.append(t);t+=im.info.get('duration',0);frames.append(im.convert('RGB'))
 print(f.stem,len(frames),t,sorted(set(b-a for a,b in zip(times,times[1:]))))
 ns=range(0,len(frames),max(1,len(frames)//27));sheet=Image.new('RGB',(900,((len(ns)+4)//5)*118));d=ImageDraw.Draw(sheet)
 for j,i in enumerate(ns):
  x=j%5*180;y=j//5*118;th=ImageOps.contain(frames[i],(180,98));sheet.paste(th,(x,y));d.text((x+3,y+99),f'{i} / {times[i]/1000:.2f}s')
 sheet.save(p/(f.stem+'.jpg'))
