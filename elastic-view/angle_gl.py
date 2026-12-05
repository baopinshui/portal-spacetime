"""Offscreen ANGLE/D3D11 validation through EGL, without launching a browser."""
import ctypes as C, os, pathlib, time, sys, hashlib, struct

DLL = pathlib.Path(os.environ.get('PORTAL_ANGLE_DLL', str(pathlib.Path.home() / 'AppData/Local/Programs/Microsoft VS Code/69047191fc')))
_dir = os.add_dll_directory(str(DLL))
E = C.WinDLL(str(DLL / 'libEGL.dll'))
G = C.WinDLL(str(DLL / 'libGLESv2.dll'))

def egl(name, ret, args):
    f=getattr(E,name);f.restype=ret;f.argtypes=args;return f

def fn(name, ret, args):
    try: f=getattr(G,name);f.restype=ret;f.argtypes=args;return f
    except AttributeError:
        address=egl('eglGetProcAddress',C.c_void_p,[C.c_char_p])(name.encode())
        if not address: raise RuntimeError(name)
        return C.WINFUNCTYPE(ret,*args)(address)

def context():
    get=egl('eglGetProcAddress',C.c_void_p,[C.c_char_p])
    platform=C.WINFUNCTYPE(C.c_void_p,C.c_uint,C.c_void_p,C.POINTER(C.c_int))(get(b'eglGetPlatformDisplayEXT'))
    attrs=(C.c_int*5)(0x3203,0x3208,0x3209,0x320A,0x3038)
    display=platform(0x3202,None,attrs)
    a,b=C.c_int(),C.c_int()
    assert egl('eglInitialize',C.c_uint,[C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_int)])(display,C.byref(a),C.byref(b))
    config=C.c_void_p();count=C.c_int()
    attrs=(C.c_int*13)(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038)
    assert egl('eglChooseConfig',C.c_uint,[C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_void_p),C.c_int,C.POINTER(C.c_int)])(display,attrs,C.byref(config),1,C.byref(count)) and count.value
    surface=egl('eglCreatePbufferSurface',C.c_void_p,[C.c_void_p,C.c_void_p,C.POINTER(C.c_int)])(display,config,(C.c_int*5)(0x3057,64,0x3056,64,0x3038))
    attrs=[0x3098,3,0x33AC,1,0x3453,1,0x3038]
    ctx=egl('eglCreateContext',C.c_void_p,[C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(C.c_int)])(display,config,None,(C.c_int*len(attrs))(*attrs))
    assert ctx and surface and egl('eglMakeCurrent',C.c_uint,[C.c_void_p]*4)(display,surface,surface,ctx)
    get=fn('glGetString',C.c_char_p,[C.c_uint]);print(get(0x1F02),get(0x1F01),flush=True)
    # WebGL-compatible EGL contexts keep requestable extensions disabled until
    # explicitly enabled, just like gl.getExtension in the actual application.
    fn('glRequestExtensionANGLE',None,[C.c_char_p])(b'GL_EXT_color_buffer_float')
    assert b'GL_EXT_color_buffer_float' in get(0x1F03)
    return display,surface,ctx

def shader(text,kind):
    create=fn('glCreateShader',C.c_uint,[C.c_uint]);s=create(kind)
    p=C.c_char_p(text.encode());fn('glShaderSource',None,[C.c_uint,C.c_int,C.POINTER(C.c_char_p),C.POINTER(C.c_int)])(s,1,C.byref(p),None)
    start=time.perf_counter();fn('glCompileShader',None,[C.c_uint])(s)
    ok=C.c_int();fn('glGetShaderiv',None,[C.c_uint,C.c_uint,C.POINTER(C.c_int)])(s,0x8B81,C.byref(ok))
    msg=C.create_string_buffer(100000);fn('glGetShaderInfoLog',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p])(s,len(msg),None,msg)
    if not ok.value:raise RuntimeError(msg.value.decode())
    return s,time.perf_counter()-start,msg.value.decode()

def program(fragment,vertex=None):
    vertex=vertex or '#version 300 es\nprecision highp float;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.-1.,0.,1.);}'
    key=hashlib.sha256((str(DLL)+str((DLL/'libGLESv2.dll').stat().st_mtime_ns)+vertex+fragment).encode()).hexdigest()
    cache=pathlib.Path(__file__).parent/'angle-cache'/(key+'.bin')
    create=fn('glCreateProgram',C.c_uint,[]);getiv=fn('glGetProgramiv',None,[C.c_uint,C.c_uint,C.POINTER(C.c_int)])
    if cache.exists():
        raw=cache.read_bytes();p=create();fmt=struct.unpack_from('<I',raw)[0];data=C.create_string_buffer(raw[4:])
        fn('glProgramBinary',None,[C.c_uint,C.c_uint,C.c_void_p,C.c_int])(p,fmt,data,len(raw)-4)
        ok=C.c_int();getiv(p,0x8B82,C.byref(ok))
        if ok.value:
            print('Loaded validated native program binary',key[:12],flush=True);return p,0.,''
        fn('glDeleteProgram',None,[C.c_uint])(p)
    vs,vt,_=shader(vertex,0x8B31);fs,ft,log=shader(fragment,0x8B30)
    print('ANGLE translation seconds',vt,ft,flush=True)
    p=create();attach=fn('glAttachShader',None,[C.c_uint,C.c_uint]);attach(p,vs);attach(p,fs)
    fn('glProgramParameteri',None,[C.c_uint,C.c_uint,C.c_int])(p,0x8257,1)
    start=time.perf_counter();fn('glLinkProgram',None,[C.c_uint])(p)
    ok=C.c_int();fn('glGetProgramiv',None,[C.c_uint,C.c_uint,C.POINTER(C.c_int)])(p,0x8B82,C.byref(ok))
    msg=C.create_string_buffer(100000);fn('glGetProgramInfoLog',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p])(p,len(msg),None,msg)
    if not ok.value:raise RuntimeError(msg.value.decode())
    seconds=time.perf_counter()-start;print('D3D11 link seconds',seconds,flush=True)
    # ANGLE can defer a failed native shader variant until its first draw, even
    # while GL_LINK_STATUS is true. Treat native compiler errors as failures.
    native_log=msg.value.decode()
    if 'error X' in native_log or 'internal error:' in native_log:raise RuntimeError(native_log)
    length=C.c_int();getiv(p,0x8741,C.byref(length))
    if length.value:
        data=C.create_string_buffer(length.value);fmt=C.c_uint();written=C.c_int()
        fn('glGetProgramBinary',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_uint),C.c_void_p])(p,len(data),C.byref(written),C.byref(fmt),data)
        cache.parent.mkdir(exist_ok=True);cache.write_bytes(struct.pack('<I',fmt.value)+data.raw[:written.value])
    return p,vt+ft+seconds,log+msg.value.decode()

if __name__=='__main__':
    context();folder=pathlib.Path(__file__).parent/'shaders'
    name=sys.argv[1] if len(sys.argv)>1 else 'raster'
    if '--translate' in sys.argv:
        for suffix,kind in [('vert',0x8B31),('frag',0x8B30)]:
            file=folder/(name+'.'+suffix)
            if not file.exists():continue
            s,sec,_=shader(file.read_text(encoding='utf8'),kind)
            result=C.create_string_buffer(8_000_000);length=C.c_int()
            fn('glGetTranslatedShaderSourceANGLE',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p])(s,len(result),C.byref(length),result)
            file.with_suffix('.'+suffix+'.hlsl').write_bytes(result.value)
            print(suffix,sec,'HLSL bytes',length.value,flush=True)
    else:
        vert=folder/(name+'.vert')
        print(program((folder/(name+'.frag')).read_text(encoding='utf8'),vert.read_text(encoding='utf8') if vert.exists() else None)[1:])
