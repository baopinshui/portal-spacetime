"""Software Vulkan EGL math checks. No browser, window, or hardware GPU work."""
import ctypes as C, os, sys
from pathlib import Path
DLL=Path.home()/'AppData/Local/Programs/Microsoft VS Code/69047191fc'
os.environ['VK_ICD_FILENAMES']=str(DLL/'vk_swiftshader_icd.json')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'elastic-view'))
from angle_gl import egl,fn,shader

def context(hardware=False):
    if hardware:
        os.environ.pop('VK_ICD_FILENAMES',None)
        manifests=list((Path(os.environ['SystemRoot'])/'System32/DriverStore/FileRepository').glob('nv*.inf_*/nv-vk64.json'))
        if manifests:os.environ['VK_ICD_FILENAMES']=str(manifests[-1])
    get=egl('eglGetProcAddress',C.c_void_p,[C.c_char_p]);platform=C.WINFUNCTYPE(C.c_void_p,C.c_uint,C.c_void_p,C.POINTER(C.c_int))(get(b'eglGetPlatformDisplayEXT'))
    display=platform(0x3202,None,(C.c_int*3)(0x3203,0x3450,0x3038))
    a,b=C.c_int(),C.c_int();assert egl('eglInitialize',C.c_uint,[C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_int)])(display,C.byref(a),C.byref(b))
    config=C.c_void_p();count=C.c_int();attrs=(C.c_int*13)(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038)
    assert egl('eglChooseConfig',C.c_uint,[C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_void_p),C.c_int,C.POINTER(C.c_int)])(display,attrs,C.byref(config),1,C.byref(count)) and count.value
    surface=egl('eglCreatePbufferSurface',C.c_void_p,[C.c_void_p,C.c_void_p,C.POINTER(C.c_int)])(display,config,(C.c_int*5)(0x3057,64,0x3056,64,0x3038))
    ctx=egl('eglCreateContext',C.c_void_p,[C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(C.c_int)])(display,config,None,(C.c_int*3)(0x3098,3,0x3038))
    assert ctx and egl('eglMakeCurrent',C.c_uint,[C.c_void_p]*4)(display,surface,surface,ctx)
    renderer=fn('glGetString',C.c_char_p,[C.c_uint])(0x1F01).decode()
    if hardware:
        if 'Vulkan' not in renderer or 'NVIDIA' not in renderer:raise RuntimeError('Hardware Vulkan unavailable: '+renderer)
    elif 'SwiftShader' not in renderer:raise RuntimeError('Expected software Vulkan: '+renderer)
    print(renderer,flush=True)
    request=fn('glRequestExtensionANGLE',None,[C.c_char_p]);request(b'GL_EXT_color_buffer_float')
    return renderer

def program(fragment):
    vertex='#version 300 es\nprecision highp float;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.-1.,0.,1.);}'
    vs,_,_=shader(vertex,0x8B31);fs,_,_=shader(fragment,0x8B30)
    p=fn('glCreateProgram',C.c_uint,[])();attach=fn('glAttachShader',None,[C.c_uint,C.c_uint]);attach(p,vs);attach(p,fs);fn('glLinkProgram',None,[C.c_uint])(p)
    ok=C.c_int();fn('glGetProgramiv',None,[C.c_uint,C.c_uint,C.POINTER(C.c_int)])(p,0x8B82,C.byref(ok))
    log=C.create_string_buffer(65536);fn('glGetProgramInfoLog',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p])(p,len(log),None,log)
    if not ok.value:raise RuntimeError(log.value.decode())
    fn('glUseProgram',None,[C.c_uint])(p);return p

def texture(unit,array,components=4):
    import numpy as np
    data=np.asarray(array,dtype='f4').reshape(-1,components);width=min(4096,max(1,len(data)));height=max(1,(len(data)+width-1)//width)
    packed=np.zeros((height,width,components),'f4');packed.reshape(-1,components)[:len(data)]=data
    t=C.c_uint();fn('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(t));fn('glActiveTexture',None,[C.c_uint])(33984+unit);fn('glBindTexture',None,[C.c_uint,C.c_uint])(3553,t)
    param=fn('glTexParameteri',None,[C.c_uint,C.c_uint,C.c_int]);param(3553,10241,9728);param(3553,10240,9728)
    fn('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,34836,width,height,0,6408,5126,packed.ctypes.data)
    return t

def target(width,height):
    import numpy as np
    t=texture(15,np.zeros((width*height,4),'f4'));fn('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,34836,width,height,0,6408,5126,None)
    f=C.c_uint();fn('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(f));fn('glBindFramebuffer',None,[C.c_uint,C.c_uint])(36160,f);fn('glFramebufferTexture2D',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_int])(36160,36064,3553,t,0)
    assert fn('glCheckFramebufferStatus',C.c_uint,[C.c_uint])(36160)==36053
    vao=C.c_uint();fn('glGenVertexArrays',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(vao));fn('glBindVertexArray',None,[C.c_uint])(vao);fn('glViewport',None,[C.c_int]*4)(0,0,width,height)

def draw(width,height):
    import numpy as np
    fn('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int])(4,0,3);out=np.zeros((height,width,4),'f4')
    fn('glReadPixels',None,[C.c_int]*4+[C.c_uint,C.c_uint,C.c_void_p])(0,0,width,height,6408,5126,out.ctypes.data)
    error=fn('glGetError',C.c_uint,[])();assert error==0,error
    return out

if __name__=='__main__':context()
