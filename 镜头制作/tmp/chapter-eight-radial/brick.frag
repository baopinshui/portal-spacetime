#version 330
uniform sampler2D wall;
uniform sampler2D plate;
#include shadow
uniform float lip;
in vec3 norm;
in vec3 point;
in vec3 local;
flat in vec3 face;
flat in vec4 bounds;
flat in float travel;
out vec4 color;
const vec2 size=vec2(1920.,1080.);
vec3 screen(vec2 p,float padding){
    return texture(wall,clamp(mix(bounds.xy,bounds.zw,p),bounds.xy+padding,bounds.zw-padding)/size).bgr;
}
void main(){
    vec3 N=normalize(norm);
    if(pass==1){color=vec4(1.);return;}
    vec3 V=normalize(eye-point);
    if(dot(N,V)<0.)discard;
    vec3 L=normalize(vec3(-.51,-.79,.53));
    vec3 R=reflect(-V,N);
    vec3 H=normalize(L+V);
    float rim=pow(1.-abs(dot(N,V)),3.);
    vec2 uv=local.xy*.5+.5;
    vec3 tex=screen(uv,.50+travel*.68);
    float diff=max(0.,dot(L,N));
    vec3 fcol;
    if(face.z>.99){
        fcol=tex*(1.+travel*(.18*diff-.15));
        fcol+=travel*(.070*pow(max(0.,dot(H,N)),32.)+.12*rim)*vec3(.84,.93,1.);
    }else{
        vec2 c=(bounds.xy+bounds.zw)*.5;
        vec3 tint=textureLod(wall,c/size,4.).bgr;
        vec3 env=texture(plate,clamp(point.xy/size+.5-R.xy*.16,vec2(.01),vec2(.99))).bgr;
        vec3 coat=vec3(.22,.25,.30)+.48*tint;
        float key=.38+.69*diff+.17*max(0.,N.x);
        float sky=.5-.5*N.y;
        float shine=pow(max(0.,dot(N,H)),34.);
        fcol=coat*key+(.09+.17*rim)*env+.10*sky*vec3(.81,.92,1.)+.23*shine;
        if(face.z<-.99)fcol=fcol*.63+.13*tex;
        if(max(max(abs(face.x),abs(face.y)),abs(face.z))<.99){
            fcol+=.12*sky+.18*rim+.15*shine;
        }else if(abs(face.z)<.1){
            float z=local.z;
            fcol*=.85+.15*smoothstep(-1.,.98,z);
            fcol*=1.-.39*(1.-smoothstep(.018,.046,abs(z-.79)));
            fcol+=.09*smoothstep(.81,.95,z);
        }
        fcol*=.46+.54*travel;
    }
    // Side camera has its own soft box to light the edge of the stack.
    if(eye.x>2000.)fcol+=vec3(.30,.33,.39)*max(0.,dot(N,normalize(eye-vec3(0.,500.,600.))));
    color=vec4(fcol*mix(1.,shade(point,N),travel),1.);
}
