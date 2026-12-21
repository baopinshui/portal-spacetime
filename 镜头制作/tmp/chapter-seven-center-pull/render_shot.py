"""Render with the original geodesic/solid pipeline and a mipmapped face decal."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
engine = here.parents[1]/'elastic-view'
sys.path.insert(0,str(engine))
driver = engine/'render_extended.py'
source = driver.read_text('utf8')
anchor = "exec(compile(source,str(HERE/'render_movie.py'),'exec'),globals())"
assert source.count(anchor)==1
mip = """active(33984+15)
param(3553,10241,9987)
param(3553,10240,9729)
F('glGenerateMipmap',None,[C.c_uint])(3553)
assert error()==0
"""
source=source.replace(anchor,
    "source=source.replace('frames=json.loads',"+repr(mip)+"+'frames=json.loads')\n"
    "source=source.replace(\"'-c:v','libx264','-crf','16'\","
    "\"'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','15'\")\n"
    +anchor)
exec(compile(source,str(driver),'exec'),{'__file__':str(driver),'__name__':'__main__'})
