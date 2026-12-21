from pathlib import Path
from time import sleep
from PIL import Image

folder = Path("tmp/rim-stress-31")
frames = [28495,28795,29052,29358,29722,29950]
sheet = Image.new("RGB",(1200,1014))
for j, frame in enumerate(frames):
    name=folder/f"final{frame}.png"
    for attempt in range(80):
        try:
            im=Image.open(name).convert("RGB")
            break
        except OSError:
            if attempt==79: raise
            sleep(.25)
    sheet.paste(im.resize((600,338),Image.LANCZOS),(600*(j%2),338*(j//2)))
sheet.save(folder/"review.jpg",quality=93)
exec(Path("tmp/chapter-two/check-captions.py").read_text("utf-8-sig").split("a=get(")[0])
assert get(folder/"before.prproj")==get(scancap.p)
