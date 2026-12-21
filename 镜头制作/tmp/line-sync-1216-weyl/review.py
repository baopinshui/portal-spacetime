from PIL import Image, ImageDraw
import json
from pathlib import Path
w=Path(__file__).resolve().parent
m=json.loads((w/'moved.json').read_text('utf8'));actual=[x.split('|') for x in (w/'verified-track.txt').read_text('utf-8-sig').splitlines() if x]
s1=sorted((int(v),name,*map(int,nums)) for v,name,*nums in actual)
s2=sorted((v,*b) for v,a,b in m)
assert s1==s2
print('live match',len(m))
ks=[54857,120689,122742,122743,123764,124280,125170,125171,125418,127836,128331,128332,128375,128383,134263,135279,138652,141571,145734,146117,147100,147394,147395,158851,160175,162269,162270,167125,167958]
sheet=Image.new('RGB',(1440,225*((len(ks)+3)//4)),(33,33,34));dw=ImageDraw.Draw(sheet)
for j,k in enumerate(ks):
 im=Image.open(w/f'pr-{k}.png').convert('RGB')
 assert im.size==(1920,1080)
 x=j%4*360;y=j//4*225;sheet.paste(im.resize((360,202)),(x,y))
 dw.text((x+6,y+204),str(k),fill='white')
 if k in [134263,167125,128332,128375,147100,147394,162270]:
  print(k,im.convert('L').point(lambda a:255 if a>80 else 0).getbbox())
sheet.save(w/'review.jpg',quality=94)