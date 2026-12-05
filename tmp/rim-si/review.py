from pathlib import Path
import av
from PIL import Image, ImageDraw

p=Path('tmp/rim-si')
src=next((p/'manim').rglob('ThinGateSI.mov'))
samples=[0,239,612,730,875,1000,1250,1594]
sheet=Image.new('RGB',(1280,360*4))
with av.open(str(src)) as c:
    s=c.streams.video[0]
    print('overlay',s.frames,s.average_rate,s.format.name)
    for j,k in enumerate(samples):
        c.seek(int(k/s.average_rate/s.time_base),stream=s)
        f=next(f for f in c.decode(s) if f.pts*s.time_base>=k/s.average_rate)
        back=Image.open(p/'delivery'/f'f{k:04d}.jpg').convert('RGBA')
        back.alpha_composite(Image.fromarray(f.to_ndarray(format='rgba')))
        back.convert('RGB').save(p/f'preview{k}.jpg',quality=94)
        thumb=back.convert('RGB').resize((640,360),Image.Resampling.LANCZOS)
        ImageDraw.Draw(thumb).text((600,340),str(k),fill='white')
        sheet.paste(thumb,(j%2*640,j//2*360))
sheet.save(p/'scout.jpg',quality=93)
