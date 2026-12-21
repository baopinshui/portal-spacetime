"""Use actual current application GLSL through native OpenGL, without a browser."""
import pathlib,sys
from chapter_film_color import film_shader
HERE=pathlib.Path(__file__).resolve().parent
source=(HERE/'render_movie.py').read_text(encoding='utf8')
anchor="exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())"
patch='''
source=source.replace("context();source=", "context();source=")
source=source.replace("p,_,_=program(source)", "source=film_shader((CAP/'solid.frag').read_text(encoding='utf8'),CAP);layout=json.loads((CAP/'render.json').read_text(encoding='utf8'));\\nif layout.get('incomingIsometry'):\\n from overview_layout import reposition_shader\\n source=reposition_shader(source)\\np,_,_=program(source)")
source=source.replace("(ROOT/'examples'/'elastic-results'/data['asset'])", "(pathlib.Path(data['assetRoot'])/data['asset'])")
source=source.replace("(ROOT/'examples'/'elastic-results'/data['asset'].replace('.psolid.gz','.lod.gz'))", "(pathlib.Path(data['assetRoot'])/data['asset'].replace('.psolid.gz','.lod.gz'))")
source=source.replace("data['textures']+data['cutTextures']", "[t for t in data['textures'] if not(t['unit'] in [5,9] and t['width']==1)]+data['cutTextures']")
'''
assert anchor in source;source=source.replace(anchor,patch+'\n'+anchor)
source=source.replace("for t in frame['textures']:update_texture(t)", "for t in frame['textures']:\n   if not(t['unit'] in [5,9] and t['width']==1):update_texture(t)")
source=source.replace("uniform('uResolution','uniform2fv',[[W,H]])\n  # Tiled", "uniform('uResolution','uniform2fv',[[W,H]])\n  uniform('uSolidColor','uniform1i',[2 if m.get('matter')=='dust' else 1])\n  # Tiled")
# A paired shot discards the two outer quarters. Trace only retained pixels,
# with the original full-size projection, derivatives, and pixel coordinates.
source=source.replace("pixels=np.empty((H,W,4),np.uint8)","pixels=np.empty((H,W,4),np.uint8)\ncentralOnly=not preview and (CAP.name.endswith('_entry') or CAP.name.endswith('_exit'))\nxStart,xStop=(W//4,3*W//4) if centralOnly else (0,W)")
source=source.replace('range(0,W,128)','range(xStart,xStop,128)').replace('min(128,W-x)','min(128,xStop-x)')
# Encode a high quality MP4 directly. Same full-resolution rays, no browser.
source=source.replace("'-c:v','libvpx-vp9','-crf','16','-b:v','0','-deadline','good','-cpu-used','5','-row-mt','1','-threads','4'", "'-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p','-threads','4','-movflags','+faststart'")
exec(compile(source,str(HERE/'render_movie.py'),'exec'),globals())
record=json.loads(output.with_suffix('.render.json').read_text(encoding='utf8'))
record['retainedCentralPixelsOnly']=centralOnly
output.with_suffix('.render.json').write_text(json.dumps(record,indent=2),encoding='utf8')
