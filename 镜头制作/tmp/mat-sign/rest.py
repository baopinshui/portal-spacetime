from setup import *
import argparse,msvcrt
guard=(B/'second-batch.lock').open('a+b')
try:msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
except OSError:sys.exit(0)
jobs=[('induced-metric','render.cjs'),('metric-time','render.cjs'),('metric-orbit','render.cjs'),('pacing-0353/orbit','render.cjs'),('pacing-0353/observers','render.cjs'),('stress21','render.cjs'),('paper-collapse','render.cjs'),('paper-collapse','tail.cjs'),('chapter-two','render.cjs'),('chapter-two-retime','render.cjs','--lead'),('hyper-gate','render.cjs'),('gate-paper-fade','render.cjs'),('w-leaves','render.cjs')]
for d in dict.fromkeys([j[0] for j in jobs]+['w-sweep']):
 if d=='w-sweep':
  for f in ('bvh.js','optics.js','release-desk.frag'):
   s=read(O/d/f)
   if f=='bvh.js':
    a='[4,"fibres",window.fibreImg]';assert a in s;s=s.replace(a,a+',[5,"signatureInk",window.signatureTextureImage]')
   if f.endswith('.frag'):
    assert mat in s;s=s.replace('uniform sampler2D contacts,fibres;','uniform sampler2D contacts,fibres,signatureInk;').replace(mat,mat+snippet.replace('inkOpacity','.16'))
   write(B/d/f,s)
  continue
 prep(d)
 h=B/d/'desk.html'
 if h.is_file():
  s=read(h).replace('gl.activeTexture(gl.TEXTURE4);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());\n  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,inkCanvas);','gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());\n  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,inkCanvas);').replace('gl.uniform1i(U.signatureInk,4);','gl.uniform1i(U.signatureInk,7);')
  assert 'TEXTURE7' in s
  write(h,s)
if '--prepare' not in sys.argv:
 for args in jobs:
  if (B/(args[0].replace('/','-')+'-'+args[1]+'.ok')).exists():continue
  if job(*args)==0: (B/(args[0].replace('/','-')+'-'+args[1]+'.ok')).touch()
