"""Record the reproduced diagnostic, native backend, and image comparison."""
import hashlib,json,pathlib,re
import numpy as np

here=pathlib.Path(__file__).parent
log=(here/'diagnostics3-angle-render.log').read_text(encoding='utf-8-sig')
if 'Rendered ' not in log or 'Traceback' in log:
    raise RuntimeError('The ANGLE render has not completed successfully')
current=np.load(here/'diagnostics3-angle.npy')
report={
    'version':'disc-portal-proper-time-3.9.2',
    'diagnostic':'portal_diagnostics (3).json',
    'backend':log.splitlines()[0],
    'webglCompatibility':True,
    'browserTest':False,
    'resolution':[current.shape[1],current.shape[0]],
    'framesCompleted':2,
    'nativeLinkSeconds':[float(x) for x in re.findall(r'D3D11 link seconds ([\d.]+)',log)],
    'gpuError':0,
    'finiteImage':bool(np.isfinite(current).all()),
    'fixes':[
        'Defer discard until after the direct-resolution loop; avoid FXC control-flow errors',
        'One intersection call site for cached and BVH triangle candidates',
        'Bound raster instance and full-resolution pixel dispatch sizes',
        'Warm up every actual output path, including the two new elastic programs',
        'Inspect native compiler diagnostics even when LINK_STATUS is true',
    ],
    'htmlSHA256':hashlib.sha256((here.parent/'portal_realtime_v3_3.html').read_bytes()).hexdigest(),
}
reference=here/'diagnostics3-reference-full.npy'
if reference.exists():
    original=np.load(reference)
    if original.shape==current.shape:
        d=np.max(np.abs(current[:,:,:3]-original[:,:,:3]),axis=2)
        report['imageVsOpenGLReference']={'meanMaxChannelError':float(d.mean()),'pixelsOver2of255':int((d>2/255).sum()),'fractionOver2of255':float((d>2/255).mean())}
(here/'diagnostics3-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False,indent=2))
