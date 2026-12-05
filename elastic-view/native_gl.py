"""Offscreen native OpenGL shader/texture validation; no browser automation."""
import ctypes as C,ctypes.wintypes as W,pathlib,json,time,sys
U=C.WinDLL('user32');G=C.WinDLL('gdi32');O=C.WinDLL('opengl32')
U.CreateWindowExW.argtypes=[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,C.c_int,C.c_int,C.c_int,C.c_int,W.HWND,W.HMENU,W.HINSTANCE,C.c_void_p];U.CreateWindowExW.restype=W.HWND
U.GetDC.argtypes=[W.HWND];U.GetDC.restype=W.HDC
O.wglCreateContext.argtypes=[W.HDC];O.wglCreateContext.restype=C.c_void_p
O.wglMakeCurrent.argtypes=[W.HDC,C.c_void_p];O.wglMakeCurrent.restype=W.BOOL
O.wglGetProcAddress.argtypes=[C.c_char_p];O.wglGetProcAddress.restype=C.c_void_p
class PFD(C.Structure):
 _fields_=[('size',W.WORD),('version',W.WORD),('flags',W.DWORD),('pixelType',C.c_ubyte),('colorBits',C.c_ubyte),('redBits',C.c_ubyte),('redShift',C.c_ubyte),('greenBits',C.c_ubyte),('greenShift',C.c_ubyte),('blueBits',C.c_ubyte),('blueShift',C.c_ubyte),('alphaBits',C.c_ubyte),('alphaShift',C.c_ubyte),('accumBits',C.c_ubyte),('accumRedBits',C.c_ubyte),('accumGreenBits',C.c_ubyte),('accumBlueBits',C.c_ubyte),('accumAlphaBits',C.c_ubyte),('depthBits',C.c_ubyte),('stencilBits',C.c_ubyte),('auxBuffers',C.c_ubyte),('layerType',C.c_ubyte),('reserved',C.c_ubyte),('layerMask',W.DWORD),('visibleMask',W.DWORD),('damageMask',W.DWORD)]
G.ChoosePixelFormat.argtypes=[W.HDC,C.POINTER(PFD)];G.SetPixelFormat.argtypes=[W.HDC,C.c_int,C.POINTER(PFD)]
def fn(name,restype,args):
 addr=O.wglGetProcAddress(name.encode())
 if addr and addr not in [1,2,3,0xffffffffffffffff]:return C.WINFUNCTYPE(restype,*args)(addr)
 f=getattr(O,name);f.restype=restype;f.argtypes=args;return f
def context():
 hwnd=U.CreateWindowExW(0,'STATIC','Portal offscreen shader test',0x80000000,0,0,64,64,None,None,None,None)
 if not hwnd:raise C.WinError()
 dc=U.GetDC(hwnd);p=PFD();p.size=C.sizeof(p);p.version=1;p.flags=0x24;p.colorBits=32;p.alphaBits=8
 pf=G.ChoosePixelFormat(dc,C.byref(p));assert pf and G.SetPixelFormat(dc,pf,C.byref(p));ctx=O.wglCreateContext(dc);assert O.wglMakeCurrent(dc,ctx)
 create=fn('wglCreateContextAttribsARB',C.c_void_p,[W.HDC,C.c_void_p,C.POINTER(C.c_int)])
 attrib=(C.c_int*7)(0x2091,4,0x2092,5,0x9126,1,0);new=create(dc,None,attrib);assert new and O.wglMakeCurrent(dc,new)
 get=fn('glGetString',C.c_char_p,[C.c_uint]);print(get(0x1F02),get(0x1F01),flush=True);return hwnd,dc,new
def shader(text,kind):
 create=fn('glCreateShader',C.c_uint,[C.c_uint]);source=fn('glShaderSource',None,[C.c_uint,C.c_int,C.POINTER(C.c_char_p),C.POINTER(C.c_int)]);compile=fn('glCompileShader',None,[C.c_uint]);iv=fn('glGetShaderiv',None,[C.c_uint,C.c_uint,C.POINTER(C.c_int)]);logfn=fn('glGetShaderInfoLog',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p]);s=create(kind);b=text.encode();p=C.c_char_p(b);source(s,1,C.byref(p),None);t=time.perf_counter();compile(s);ok=C.c_int();iv(s,0x8B81,C.byref(ok));length=C.c_int();iv(s,0x8B84,C.byref(length));log=C.create_string_buffer(max(1,length.value));logfn(s,len(log),None,log)
 if not ok.value:raise RuntimeError(log.value.decode())
 return s,time.perf_counter()-t,log.value.decode()
def program(fragment,vertex=None):
 vertex=vertex or '#version 300 es\nprecision highp float;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.-1.,0.,1.);}'
 vs,_,_=shader(vertex,0x8B31);fs,sec,log=shader(fragment,0x8B30);create=fn('glCreateProgram',C.c_uint,[]);p=create();attach=fn('glAttachShader',None,[C.c_uint,C.c_uint]);attach(p,vs);attach(p,fs);fn('glLinkProgram',None,[C.c_uint])(p);ok=C.c_int();fn('glGetProgramiv',None,[C.c_uint,C.c_uint,C.POINTER(C.c_int)])(p,0x8B82,C.byref(ok))
 if not ok.value:
  msg=C.create_string_buffer(100000);fn('glGetProgramInfoLog',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p])(p,len(msg),None,msg);raise RuntimeError(msg.value.decode())
 return p,sec,log
if __name__=='__main__':
 context();folder=pathlib.Path(__file__).parent/'shaders';report=[]
 for file in folder.glob('*.frag'):
  print('compile',file.name,flush=True);p,t,log=program(file.read_text(encoding='utf8'));report.append(dict(file=file.name,seconds=t,log=log));print('OK',t,log,flush=True)
 (folder.parent/'shader-verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
