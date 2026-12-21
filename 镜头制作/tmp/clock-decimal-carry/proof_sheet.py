from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parent
s=Image.new('RGB',(1024,227),(22,24,28))
for i,g in enumerate([39174,39509,39679,39879]):
 im=Image.open(p/f'pr{g}.png').convert('RGB')
 s.paste(im.crop((35,620,460,952)).resize((256,200),Image.Resampling.LANCZOS),(i*256,0))
 tc=f'{g//3600:02d}:{g//60%60:02d}:{g%60:02d}'
 ImageDraw.Draw(s).text((12+i*256,202),tc,font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',18),fill='white')
s.save(p/'钟面进位核对.jpg',quality=95)
