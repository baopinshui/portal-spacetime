"""Separate the moving mouth's first-hit silhouette from its traced image."""
import pathlib,json,ctypes as C,sys
import numpy as np
from PIL import Image
from native_gl import context,fn,program
from overview_layout import reposition_shader
HERE=pathlib.Path(__file__).resolve().parent
OUT=HERE.parent/'视频输出/双门同框/边界诊断';OUT.mkdir(exist_ok=True)
INDEX=int(sys.argv[1]) if len(sys.argv)>1 else 420
frame=json.loads((HERE/'video-rel-overview/frames.json').read_text(encoding='utf8'))[INDEX]
source=reposition_shader((HERE/'shaders/solid.frag').read_text(encoding='utf8'))
main=source[source.index('void main(){'):source.index('  float axisK=')]
source=source[:source.index(' struct PB{')]+'''uniform int testMode;uniform float testLambda;\n'''+main+'''
 if(testMode==1){float lo,hi;bool ok=pmMouthTube(1,vec4(rayTime,q),vec4(rayDT,v),FAR,lo,hi);outColor=vec4(lo,hi,ok?eoValue(vec4(rayTime,q),vec4(rayDT,v),lo).x:99.,ok?eoValue(vec4(rayTime,q),vec4(rayDT,v),hi).x:99.);return;}
 if(testMode==2){outColor=vec4(eoValue(vec4(rayTime,q),vec4(rayDT,v),testLambda),1.);return;}
 if(testMode>=3){PM P;vec4 e=pmLocate(1,vec4(rayTime,q)+testLambda*vec4(rayDT,v),P);if(testMode==3)outColor=pmInverse(P,vec4(rayDT,v));if(testMode==4)outColor=P.F[0];if(testMode==5)outColor=P.F[1];if(testMode==6)outColor=e;if(testMode==7)outColor=vec4(rayDT,v);return;}
 float hit=pmHit(q,v,rayTime,rayDT,1,FAR);
 outColor=vec4(hit,pmHitEvent.yzw);
}
'''
context();p,_,_=program(source);F=fn
F('glUseProgram',None,[C.c_uint])(p)
for name,u in frame['uniforms'].items():
 l=F('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])(p,name.encode())
 if l<0:continue
 kind=u['kind'];args=u['args']
 if kind.startswith('uniformMatrix'):
  k=int(kind[13]);a=np.array(args[1],np.float32);F('glU'+kind[1:],None,[C.c_int,C.c_int,C.c_ubyte,C.c_void_p])(l,a.size//(k*k),False,a.ctypes.data)
 elif kind.endswith('v'):
  a=np.array(args[0],np.int32 if kind.endswith('iv') else np.float32);size=int(kind[7]);F('glU'+kind[1:],None,[C.c_int,C.c_int,C.c_void_p])(l,a.size//size,a.ctypes.data)
 else:F('glU'+kind[1:],None,[C.c_int,C.c_int if kind.endswith('i') else C.c_float])(l,args[0])
W,H=1920,1080;t=C.c_uint();F('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(t));F('glBindTexture',None,[C.c_uint,C.c_uint])(3553,t.value)
F('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,34836,W,H,0,6408,5126,None)
fb=C.c_uint();F('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(fb));F('glBindFramebuffer',None,[C.c_uint,C.c_uint])(36160,fb.value)
F('glFramebufferTexture2D',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_int])(36160,36064,3553,t.value,0)
vao=C.c_uint();F('glGenVertexArrays',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(vao));F('glBindVertexArray',None,[C.c_uint])(vao.value)
F('glViewport',None,[C.c_int]*4)(0,0,W,H);F('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int])(4,0,3)
result=np.empty((H,W,4),'f4');F('glReadPixels',None,[C.c_int]*4+[C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,result.ctypes.data)
assert F('glGetError',C.c_uint,[])()==0
result=result[::-1].copy();np.save(OUT/f'first-hit-{INDEX}.npy',result)
Image.fromarray(np.uint8(result[:,:,0]<1e10)*255).save(OUT/f'first-hit-{INDEX}.png')
print('Saved first-hit silhouette',OUT)
for mode in range(1,8):
 l=F('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])(p,b'testMode');F('glUniform1i',None,[C.c_int,C.c_int])(l,mode)
 l=F('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])(p,b'testLambda');F('glUniform1f',None,[C.c_int,C.c_float])(l,4.958575232712815)
 F('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int])(4,0,3)
 values=np.empty((H,W,4),'f4');F('glReadPixels',None,[C.c_int]*4+[C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,values.ctypes.data)
 values=values[::-1].copy();np.save(OUT/f'probe-{mode}.npy',values)
 print('PROBE',mode,values[602,1240].tolist(),flush=True)
