"""Build v3.3 from the material and geometry sources, never from the release HTML."""
from pathlib import Path
import sys, json, subprocess
from shader import variants
from frequency import all_programs
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
def read(name):return (HERE/name).read_text('utf8')
from_stdin=sys.argv[1:2]==['--from-stdin']
base=sys.stdin.buffer.read() if from_stdin else subprocess.check_output(['node',str(HERE.parent/'build.cjs'),'--emit-base'])
src=base.decode('utf8')
# Keep the layout anchors for the UI independent of shader pruning.
lines=src.splitlines()
atlas=next(i for i,line in enumerate(lines) if line.startswith('<script>/* Exact atlas'))
L=dict(enumerate(lines[:7329],1))
L[7330]='\n'.join(lines[7329:atlas])
L.update(enumerate(lines[atlas:],12220))
def edit(n,a,b,count=1):
    if L[n].count(a)!=count:raise ValueError((n,a,L[n].count(a)))
    L[n]=L[n].replace(a,b)
def before(n,s):L[n]=s+'\n'+L[n]
def after(n,s):L[n]+='\n'+s
def sub(n,**pairs):
    for a,b in pairs.items(): edit(n,a,b)
L[5]='<title>传送门 · 基于广义相对论与Weyl几何</title>'
L[46]=L[46].replace('INERTIAL PORTALS / LORENTZ HOLONOMY','WEYL GEOMETRY / v3.3').replace('扁圆盘传送门','缩放传送门').replace('同一个空间，多对传送门。逐像素追踪时空测地线与实际击中事件。','按 H 隐藏面板 · X 选择当地静止观者')
wave=json.loads((ROOT/'examples'/'weyl-v33'/'wave.json').read_text('utf8'))
before(7330,'<script id="motionScene" type="application/json">'+json.dumps(wave,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')+'</script>')
before(7330,variants(src))
L[14629]="const VERSION='disc-portal-3.3-weyl-unified', startModel=new URLSearchParams(location.search).get('model');"
edit(16723,'state:{pair:', 'state:{...(camera.state.ruler!==undefined?{ruler:camera.state.ruler}:{}),pair:')
L[17080]=read('editor.js')+'\n'+L[17080]+'installScaleEditor();'
edit(14900,"finite:'fragmentShader'", "sim:'simfragmentShader',simSolid:'simsolidFragmentShader',finite:'fragmentShader'")
edit(16491,"unifiedStages=[","unifiedStages=['sim','simSolid',")
after(16431,"  if(passLocations['uScaleMap[0]'])bindSimilarity();")
# The full segment solver already supports arbitrary chart histories. A scaled
# projection cannot use legacy equal-radius pixel bounds for material culling.
after(15701," if(geometry.scaled){materialPass=true;try{currentMaterialTiles=null;const p=properPrograms.simSolid;drawPass(p.program,p.locations,view);diagnostics.materialCoverage=1;}finally{materialPass=false;}return;}")
edit(14900,"sim:'simfragmentShader'", "sim:'simfragmentShader',simFixed:'fixedScaleShader'")
edit(16491,"['sim','simSolid'", "['sim','simFixed','simSolid'")
L[16487]="""function unifiedGeometryKind(){
 const p=geometry.proper;
 if(p?.thin)return 'thin';
 if(params.h>=params.a)return 'singular';
 if(geometry.pulsing)return 'sim';
 if(geometry.scaled||p?.segmented)return 'simFixed';
 return 'finite';
}"""
for phase in ['geometry','bodies','controls','passages','pairs','workspace','film']:
    exec(compile(read(phase+'.py'),phase+'.py','exec'))
html=all_programs('\n'.join(L.values())+'\n')
html=pair_programs(html)
html=developed_passage(html)
# Install before compilation so the saved language also applies to startup and failures.
catalog=json.dumps(json.loads(read('english.json')),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
language=read('language.js').replace('/* ENGLISH_CATALOG */',catalog)
anchor='<script id="atlasFragmentShader"'
assert html.count(anchor)==1
html=html.replace(anchor,'<script>'+language+'</script>\n'+anchor)
out=Path(sys.argv[1]) if len(sys.argv)>1 and not from_stdin else ROOT/'portal_realtime_v3_3.html'
out.write_bytes(html.encode('utf8'))
print(out,len(html))
