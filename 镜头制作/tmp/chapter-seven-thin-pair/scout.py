from PIL import Image,ImageDraw
from pathlib import Path
w=Path(__file__).resolve().parent
ks=[0,46,98,162,235,325,408,610,770,916,1049,1190,1349]
out=Image.new('RGB',(1020,((len(ks)+2)//3)*209))
for i,k in enumerate(ks):
    hard=w/f'hard-scout-{k:04}.png';soft=w/f'soft-scout-{k-327:04}.png'
    if not hard.exists():continue
    im=Image.open(hard).convert('RGB')
    if soft.exists():
        h=im.crop((480,0,1440,1080));im.paste(h,(960,0));im.paste(Image.open(soft),(0,0))
    x=i%3*340;y=i//3*209
    out.paste(im.resize((340,191)),(x,y));ImageDraw.Draw(out).text((x,y+191),str(k))
out.save(w/'scout.jpg',quality=93)
