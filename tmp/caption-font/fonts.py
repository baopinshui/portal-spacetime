from scancap import *
from fontTools.ttLib import TTFont
import os
r=E.fromstring(gzip.decompress(p.read_bytes()));a,b=get(r)
chars=set()
for z in a:
 raw=base64.b64decode(z.text);rawtext=f.read_string(raw,288+f.u32(raw,288));chars.update(rawtext)
 if '在柱面上通过' in rawtext:print(repr(rawtext),[(hex(ord(t)),t) for t in rawtext])
for path in [Path(os.environ['LOCALAPPDATA'])/'Microsoft/Windows/Fonts/MiSansVF.ttf',Path('C:/Windows/Fonts/msyhbd.ttc'),Path('C:/Windows/Fonts/Dengb.ttf')]:
 font=TTFont(path,fontNumber=0); cmap=font.getBestCmap();print(path.name,font['name'].getDebugName(6),'missing',repr(''.join(sorted(c for c in chars if ord(c) not in cmap))))
from PIL import Image
src=Path(os.environ['TEMP'])/'codex-clipboard-23958398-370f-4247-ac15-4d07e21fc20c.png'
if src.exists():
 im=Image.open(src); im.resize((im.width*3,im.height*3)).save('tmp/caption-font/ref.png')
