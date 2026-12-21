from pathlib import Path
import types,sys
here=Path(__file__).resolve().parent
# The steel shot has its own cached packets and no gel or external material dependencies.
src=here.parent/'chapter-eight-gel-split/base_gel.py'
base=types.ModuleType('base_gel')
base.__file__=str(src)
sys.modules['base_gel']=base
exec(compile(src.read_text('utf8').split('manifests=')[0],str(src),'exec'),vars(base))
base.manifests=[None]*3
sys.path.insert(0,str(here.parent/'chapter-eight-steel-dual'))
import steelmark as steel
assert steel.data==here.parent/'chapter-eight-steel-mark'
source=(steel.data/'diag.glsl').read_text('utf8')
source=source.replace('float vm=0.,plastic=0.;uniform float stressMax; uniform bool strainMode;','float vm=0.;').replace('plastic=mix(fields[i].z,fields[i+3].z,stressPhase);','').replace('float u=strainMode?plastic/.15:vm/stressMax;','float u=vm/4500.;')
steel.orig=lambda:source
shot=steel.sc.shot.bodies.__globals__
at=next(i for i,x in enumerate(shot['src']) if x.strip().startswith('[-.62,-.72,0,.72]'))
raw=shot['chunk']
shot['chunk']=lambda x,y:raw(at+1,at+4) if (x,y)==(14788,14791) else raw(x,y)
cam=steel.Scene(2)
steel.titles=lambda *args:None
im,report=steel.film(650,cam)
print(im.size,report)
im.save(here/'steel-clean.png')
