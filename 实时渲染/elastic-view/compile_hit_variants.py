"""Compile generated specializations without opening or automating a browser."""
import pathlib,json,time
from native_gl import context,program
root=pathlib.Path(__file__).resolve().parent;context();report=[]
for name in ['fragmentShader.frag','thinFragmentShader.frag','mapUnits.frag','resolveSolid.frag','direct.frag','raster.frag','genericSolid.frag']:
 src=(root/'shaders'/name).read_text(encoding='utf8')
 vertex=(root/'shaders/raster.vert').read_text(encoding='utf8') if name=='raster.frag' else None
 start=time.perf_counter();p,seconds,log=program(src,vertex)
 row={'shader':name,'linked':bool(p),'fragmentCompileSeconds':seconds,'compileAndLinkSeconds':time.perf_counter()-start,'log':log};report.append(row);print(row,flush=True)
 (root/'hit-variant-compilation.json').write_text(json.dumps(report,indent=2))
