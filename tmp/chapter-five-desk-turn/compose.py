from pathlib import Path
import os

from PIL import Image, ImageDraw

work = Path(__file__).resolve().parent
left = work.parent / 'rim-video-repair/frames/chapter-five-boost' / 'delivery'
out = work / 'composite'
out.mkdir(exist_ok=True)

for k in range(291):
    name = f'f{k:04}.jpg'
    source = left / name
    target = out / name
    t = min(1, max(0, (k-140) / 32))
    width = round(960*t**3*(10 + t*(-15 + 6*t)))
    if width == 0:
        if not target.exists():
            os.link(source, target)
        continue
    boundary = 1920-width
    # Move the left image's optical centre into the shrinking viewport.
    # The right-hand camera and its models retain their original aspect ratio.
    offset = width//2
    frame = Image.new('RGB', (1920,1080))
    with Image.open(source) as original:
        frame.paste(original.crop((offset,0,offset+boundary,1080)),(0,0))
    with Image.open(work.parent/'chapter-five-desk-split'/'delivery'/name) as desk:
        frame.paste(desk.crop((0,0,width,1080)),(boundary,0))
    divider = ImageDraw.Draw(frame, 'RGBA')
    divider.rectangle((boundary-3,0,boundary+2,1079), fill=(24,28,33,158))
    divider.rectangle((boundary-2,0,boundary+1,1079), fill='#edf3f5')
    frame.save(target,quality=97,subsampling=0)
