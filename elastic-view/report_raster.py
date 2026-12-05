"""Summarize reproducible full-surface native reference comparisons."""
import pathlib,json,hashlib
import numpy as np
P=pathlib.Path(__file__).parent
checks=[];performance=[]
for size in ['640','1912']:
 new=P/f'raster-final-{size}';old=P/f'reference-final-{size}'
 a=np.load(new.with_suffix('.npy'));b=np.load(old.with_suffix('.npy'));delta=np.abs(a-b).max(2)
 check={'resolution':[a.shape[1],a.shape[0]],'pixels':delta.size,'maxChannelDifference':float(delta.max()),'meanMaxChannelDifference':float(delta.mean()),'pixelsAbove2Over255':int((delta>2/255).sum()),'reference':old.name,'candidate':new.name}
 assert np.isfinite(a).all() and np.isfinite(b).all()
 assert check['meanMaxChannelDifference']<2e-5 and check['pixelsAbove2Over255']/delta.size<.0005,check
 checks.append(check)
 after=json.loads(new.with_suffix('.performance.json').read_text());before=json.loads(old.with_suffix('.performance.json').read_text())
 performance.append({'resolution':after['resolution'],'beforeMS':before['medianMS'],'afterMS':after['medianMS'],'speedup':before['medianMS']/after['medianMS'],'beforeSamplesMS':before['samplesMS'],'afterSamplesMS':after['samplesMS'],'cpuCandidateSamplesMS':after.get('cpuCandidateSamplesMS')})
sha=lambda name:hashlib.sha256((P/name).read_bytes()).hexdigest()
report={'version':'disc-portal-proper-time-3.9.1','case':'rel_center, observer 6 s, material Y=0 cut, stress colors','backend':'Native offscreen OpenGL; not browser WebGL FPS. Full-resolution raster prepass rebuilt every measured frame. CPU selection reported separately.','reference':'Previous full-surface shader, with the same corrected intrinsic-depth bounds; no geometric LOD.','default':'exact raster / direct resolve / full geodesic fallback; transfer interpolation remains optional','measurements':performance,'candidateTimeWindowSeconds':.1,'fullResolution100FPSVerified':False,'shaderSHA256':sha('shaders/solid.frag'),'rasterVertexSHA256':sha('shaders/raster.vert'),'rasterFragmentSHA256':sha('shaders/raster.frag'),'htmlSHA256':sha('../portal_realtime_v3_3.html')}
optional=P/'raster-mapped-1912.performance.json'
if optional.exists():
 value=json.loads(optional.read_text());delta=np.abs(np.load(P/'raster-mapped-1912.npy')-np.load(P/'raster-final-1912.npy')).max(2)
 report['optionalTransfer']={'resolution':value['resolution'],'afterMS':value['medianMS'],'approximate':True,'meanMaxChannelDifferenceFromDirect':float(delta.mean()),'pixelsAbove2Over255':int((delta>2/255).sum()),'defaultEnabled':False}
(P/'performance-summary.json').write_text(json.dumps(report,indent=2),encoding='utf8')
(P/'raster-verification.json').write_text(json.dumps({'comparisons':checks,'hamiltonianCheck':json.loads((P/'stationary-verification.json').read_text()),'hostRegression':'tests/elastic-raster.cjs; tests/elastic-load.cjs; tests/units-elastic.cjs; tests/units-physics.cjs'},indent=2),encoding='utf8')
print(json.dumps({'measurements':performance,'comparisons':checks},indent=2))
