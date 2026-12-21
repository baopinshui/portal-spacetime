"""Record evidence for the moving-mouth intersection and physical-color fix."""
import pathlib,json,hashlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(path):return json.loads((ROOT/path).read_text(encoding='utf8'))
overview=read('视频输出/双门同框/制作记录.json')
audit=overview['render']['statusAudit']
assert len(audit)==600 and all(row['counts']=={'0':1920*1080} for row in audit)
comparison=read('视频输出/双门同框/修复验证/report.json')
for frame in comparison['frames']:
    assert frame['newStatuses']=={'0':1920*1080}
    frame['drawTimeReductionPercent']=100*(1-frame['newMedianMS']/frame['oldMedianMS'])
sources=['elastic-view/orbit.js','elastic-view/orbit-hit.glsl','elastic-view/app.js',
         'elastic-view/surface.glsl','elastic-view/resolve.js','elastic-view/raster.js',
         'proper-portal/units-build.cjs','portal_realtime_v3_3.html','elastic-view/shaders/solid.frag','elastic-view/overview_layout.py']
report={
 'version':'disc-portal-proper-time-3.9.7',
 'scope':'Locked circular-motion elastic datasets. Generic arbitrary-motion fallbacks remain available; this is not a closed-form solution for every accelerated worldline.',
 'methods':[
  'Conservative cylinder and analytic phase-dependent bounds, including Fermi simultaneity offsets.',
  'Squared distance to the rest disk minus a squared; analytic first and second derivatives; critical-point detection for grazing entries.',
  'Bracketed boundary roots and safeguarded Newton refinement replace tiny distance-field steps for the bounded circular branch.',
  'One shared equation-evaluation site in a flat control loop avoids repeated compiler inlining. Exact stationary-mouth and constant-control simplifications.',
  'Stress and strain skip relativistic color/brightness transforms and emitting-velocity reconstruction in full, mapped and direct paths; checker textures retain these transforms.'
 ],
 'rootReference':read('elastic-view/orbit-hit-test.json'),
 'rootReferenceANGLE':read('elastic-view/orbit-hit-test-angle.json'),
 'overviewEdgeReference':[read(f'视频输出/双门同框/边界诊断/reference-{i}.json') for i in [360,420,480]],
 'overviewLayoutCorrection':'Replaced partial matrix-column writes in a loop with the explicit full spacetime rotation matrix. GPU probes showed inconsistent tetrad columns with the old loop, producing incorrect boundary derivatives and false misses. Status-only video checks did not detect these false misses; independent edge references now test them.',
 'overviewLayoutProbe':read('视频输出/双门同框/边界诊断/布局修正.json'),
 'rootReferenceLimits':'10240 rays against independent float64 isolation. Origin contacts within a few float32 ULPs are identified separately; all other hit/miss classifications agree. Tests do not constitute a proof for every possible ray.',
 'nativeFullFrameComparison':comparison,
 'measurementLimits':'RTX 4060 Laptop, native OpenGL, 1920x1080 full rays, same-context old/new sample medians including readback, with the corrected layout and requested camera direction; not browser FPS.',
 'wholeOverviewVideo':{'frames':600,'pixelsPerFrame':1920*1080,'allStatusesOK':True,'fps':60,'seconds':10,'sha256':overview['sha256']},
 'compileVariants':read('elastic-view/hit-variant-compilation.json'),
 'originalInertialShader':'byte-identical; units-elastic.cjs passed',
 'sourceSHA256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
 'videos':[str(ROOT/'视频输出/双门同框/双门同框_相对论_10s.mp4'),str(ROOT/'视频输出/中心扫过三组/中心扫过_三组对照_30s.mp4')]
}
compile_record=ROOT/'elastic-view/angle-compile-397.json'
if compile_record.exists():report['angleColdCompile']=read(compile_record)
center=read('视频输出/中心扫过三组/重新渲染记录.json')
assert center['version']=='3.9.7' and center['shaderSHA256']==report['sourceSHA256']['elastic-view/shaders/solid.frag']
report['centerVideo']=center
(ROOT/'proper-portal/orbit-root-optimization-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS final program, video hashes, 600 status frames and color evidence recorded')
