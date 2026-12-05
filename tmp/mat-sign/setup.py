from pathlib import Path
import shutil,re,subprocess,sys,os,time
from imageio_ffmpeg import get_ffmpeg_exe
B=Path('tmp/mat-sign').resolve(); O=Path('tmp').resolve()
def read(p):return p.read_text(encoding='utf-8-sig')
def write(p,s):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf8')
approved=read(O/'desk-signature-outline/desk.html')
mat='vec2 mat=(uv-.5)*vec2(18.4,9.8);'
snippet=approved.split(mat)[1].split('coverage*inkOpacity);')[0]+'coverage*inkOpacity);\n      }'
ink=approved[approved.index('  const inkCanvas='):approved.index('  gl.uniform1i(U.depthMap')].replace('gl.uniform1i(U.signatureInk,4);','window.signatureTextureImage=inkCanvas;gl.uniform1i(U.signatureInk,4);gl.uniform1f(U.inkOpacity,.16);')
def html(s):
 assert mat in s and "const names='" in s
 a='uniform vec4 markerA,markerB,castState,exitClip;'
 if a not in s:a='uniform sampler2D depthMap'
 if a.endswith(';'): s=s.replace(a,a+'uniform sampler2D signatureInk;uniform float inkOpacity;')
 else:s=s.replace(a,'uniform sampler2D signatureInk;uniform float inkOpacity;'+a)
 s=s.replace(mat,mat+snippet).replace("const names='","const names='signatureInk inkOpacity ",1)
 assert 'gl.uniform1i(U.depthMap,1)' in s
 return s.replace('gl.uniform1i(U.depthMap,1)',ink+'gl.uniform1i(U.depthMap,1)',1)
def shell(s):
 if 'uniform sampler2D nodes,tri,art;' not in s:return s
 a="bind(2,'art');";b='if(material==9){vec4 u=face(id+4);'
 assert a in s and b in s
 return s.replace('uniform sampler2D nodes,tri,art;','uniform sampler2D nodes,tri,art,signatureInk;').replace(b,'''if(material==1 && normalize(cross(face(id+1).xyz,face(id+2).xyz)).z>.98){vec4 u=face(id+4);vec2 coord=vec2(face(id).w,face(id+1).w)+u.xy*bary.x+u.zw*bary.y;vec2 v=((coord-.5)*vec2(18.4,9.8)-vec2(-.15,-.28))/vec2(14.,3.5)+.5;if(all(greaterThanEqual(v,vec2(0)))&&all(lessThanEqual(v,vec2(1))))surface=mix(surface,vec3(1),texture(signatureInk,vec2(v.x,1.-v.y)).a*.16);}
 '''+b).replace(a,'''bind(3,'signatureInk');sg.texImage2D(sg.TEXTURE_2D,0,sg.RGBA,sg.RGBA,sg.UNSIGNED_BYTE,window.signatureTextureImage);sg.generateMipmap(sg.TEXTURE_2D);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MIN_FILTER,sg.LINEAR_MIPMAP_LINEAR);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MAG_FILTER,sg.LINEAR);
 '''+a)
def prep(d):
 orig=O/d;dest=B/d;dest.mkdir(parents=True,exist_ok=True)
 for f in orig.iterdir():
  if f.is_file() and f.suffix in ('.cjs','.js','.html','.frag') and (f.suffix!='.html' or f.name=='desk.html'):
   s=read(f)
   if f.name=='desk.html':s=html(s)
   if f.suffix=='.js':s=shell(s)
   write(dest/f.name,s)
def job(d,script='render.cjs',*args):
 env=os.environ.copy();env['ORBIT_FF']=get_ffmpeg_exe()
 print('START',d,script,time.strftime('%H:%M:%S'),flush=True)
 with (B/(d.replace('/','-')+'-'+script+'.log')).open('w') as log:
  ret=subprocess.run(['node','-r',str(B/'fallback.cjs'),str(B/d/script),*args],env=env,stdout=log,stderr=subprocess.STDOUT).returncode
 print('END',d,ret,time.strftime('%H:%M:%S'),flush=True)
 if ret:print((B/(d.replace('/','-')+'-'+script+'.log')).read_text(errors='replace')[-1200:],flush=True)
 return ret
if __name__=='__main__':
 for d in sys.argv[1:]:
  try:prep(d);job(d)
  except Exception as e:print('FAILED',d,repr(e),flush=True)
