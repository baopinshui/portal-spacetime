"""Convert packed Blender material channels to WebGL data textures."""
import sys
from pathlib import Path
from PIL import Image
dest=Path(__file__).resolve().parent/'道具'
def channel(name,n):
    with Image.open(Path(sys.argv[1])/('portal_gun_'+name+'.png')) as im:
        return im.convert('L').resize((n,n),Image.Resampling.LANCZOS)
n=2048
base,ao,em=[channel(k,n) for k in ['BaseColor','AO','Emission']]
Image.merge('RGB',(base,ao,em)).save(dest/'color.webp',lossless=True,method=4)
n=1536
normal=Image.open(Path(sys.argv[1])/'portal_gun_Normal.png').convert('RGB').resize((n,n),Image.Resampling.LANCZOS)
u,v,_=normal.split()
Image.merge('RGBA',(u,v,channel('Metallic',n),channel('Roughness',n))).save(dest/'pbr.webp',lossless=True,method=4)