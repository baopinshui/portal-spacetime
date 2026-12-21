from lens import gl,shot,wd,np,Image
from PIL import ImageFilter
from functools import lru_cache
# Use the established chapter-six clock shader and the original face-to-rim radius.
fragment="""#version 430
uniform float seconds;
uniform float radius;
out vec4 pixel;
"""+(wd.parent/'chapter-six-flip-clocks/dial.glsl').read_text('utf8')+"""
void main(){
    vec2 p=(gl_FragCoord.xy-vec2(radius+2.))/(radius);
    float r=length(p);
    vec3 face=analogDial(p/.887,seconds);
    float theta=atan(p.y,p.x);
    float f=.5+.25*sin(2.*theta-.62)+.16*sin(5.*theta-1.3)+.10*sin(9.*theta+.18);
    float q=smoothstep(.88,.91,r)*(1.-smoothstep(.958,.977,r));
    vec3 gold=mix(vec3(.47,.275,.118),vec3(1.,.872,.567),.25+.68*f);
    vec3 rim=mix(vec3(.29,.154,.076),gold,.3+.70*q);
    rim=mix(rim,vec3(.995,.932,.667),(.25+.72*f)*
          (1.-smoothstep(.0018,.009,abs(r-.915))));
    rim*=1.-.50*(1.-smoothstep(.001,.005,abs(r-.959)));
    rim=mix(rim,vec3(.96,.754,.41),.85*(1.-smoothstep(.001,.006,abs(r-.981))));
    pixel=vec4(r<.887?face:rim,1.-smoothstep(.997,1.002,r));
}
"""
class Dial:
    def __init__(self):
        ctx=self.ctx=gl.create_standalone_context(require=430)
        self.radius=288
        self.p=ctx.program(vertex_shader=shot.VERT,fragment_shader=fragment)
        self.p['radius'].value=self.radius
        self.va=ctx.vertex_array(self.p,[])
        self.fb=ctx.framebuffer([ctx.texture((2*self.radius+4,)*2,4,dtype='f1')])
    def draw(self,t,size):
        self.fb.use()
        self.p['seconds'].value=t
        self.va.render(vertices=3)
        im=Image.frombytes('RGBA',self.fb.size,self.fb.read(components=4,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        im=im.resize((size,size),Image.Resampling.LANCZOS)
        tile=Image.new('RGBA',(size+36,size+36))
        tile.paste((8,12,14,164),(18,23,18+size,23+size),im.getchannel('A'))
        tile=tile.filter(ImageFilter.GaussianBlur(6))
        tile.alpha_composite(im,(18,18))
        return tile
