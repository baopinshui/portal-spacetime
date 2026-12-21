#version 330
in vec2 uv;
in vec2 plane;
flat in vec2 origin;
in vec2 letter;
flat in vec4 info;
flat in vec4 vel;
flat in vec2 dim;
uniform sampler2D atlas;
uniform sampler2D original;
uniform sampler2D margin;
uniform vec3 cam;
uniform sampler2DArray sdf;
uniform float now;
uniform float dimmer;
uniform float zoom;
uniform float intensity;
uniform float emphasis;
out vec4 pixel;
float sat(float x){return clamp(x,0.,1.);}
void main(){
    float id=info.x;
    float power=id<0.?0.:vel.x;
    vec2 b=min(uv,1.-uv)*dim;
    float edge=min(b.x,b.y);
    vec2 screen=(plane-cam.xy*vec2(24.,13.5))/vec2(960.,540.)*zoom;
    float vig=1.-intensity*(.23*dot(screen,screen)+.12);
    bool core=max(abs(origin.x),abs(origin.y))<10.;
    vec2 resting=(origin+uv-.5)/20.;
    vec2 st=vec2(.5)+(resting-cam.xy/20.)*cam.z;
    if(core && power<=0.){
        vec3 col=texture(original,st).bgr;
        if(max(abs(st.x-.5),abs(st.y-.5))>.5)col=texture(margin,.5+resting).bgr*dimmer/.28;
        pixel=vec4(col*vig*(1.-emphasis*.19),1.);
        return;
    }
    float f=info.y+now/3.;
    vec2 tile=(floor(f)+vec2(0,1));
    float mip=clamp(log2(80./(dim.x*zoom)),0.,2.);
    vec2 pad=vec2(.5*exp2(ceil(mip))+.6);
    vec2 local=mix(pad,vec2(80.,45.)-pad,uv);
    vec2 p0=vec2(mod(tile.x,200.),floor(tile.x/200.))*vec2(80.,45.);
    vec2 p1=vec2(mod(tile.y,200.),floor(tile.y/200.))*vec2(80.,45.);
    vec3 a=textureLod(atlas,(p0+local)/vec2(16000.,9000.),mip).bgr;
    vec3 c=textureLod(atlas,(p1+local)/vec2(16000.,9000.),mip).bgr;
    vec3 shot=mix(a,c,fract(f));
    if(core)shot=texture(original,st).bgr/dimmer;
    float border=mix(.36,.51,intensity);
    float grid=smoothstep(border-.24,border+.24,edge);
    vec3 bg=mix(vec3(.08,.085,.106),shot,core?1.:grid)*dimmer*vig*(1.-emphasis*.19);
    if(power<=0.){pixel=vec4(bg,1.);return;}
    float mask=info.z;
    float d=texture(sdf,vec3(letter,id)).r;
    if(d<-(1.-mask)*46.) discard;
    bool small=id<2.5;
    bool gold=id>=2.5 && id<4.5;
    float y=letter.y;
    vec3 light=gold?vec3(1.,.972,.56):vec3(.69,1.,.99);
    vec3 middle=gold?vec3(1.,.695,.09):vec3(.12,.895,1.);
    vec3 bottom=gold?vec3(1.,.353,.032):vec3(.07,.48,1.);
    vec3 high=mix(light,middle,smoothstep(-.03,.62,y));
    high=mix(high,bottom,smoothstep(.49,1.08,y)*.88);
    if(small)high=mix(vec3(1.,.986,.90),vec3(1.,.873,.65),smoothstep(.3,1.,y));
    float grey=dot(shot,vec3(.23,.68,.09));
    float contrast=clamp((grey-.39)*1.2,-.43,.58);
    vec3 ink=high*(.92+contrast*.81)+(shot-vec3(grey))*.27+shot*.15;
    ink=mix(ink,vec3(1.0),max(0.,contrast)*.24);
    if(small) ink=mix(ink,high,.56);
    ink*=1.-.38*(1.-smoothstep(.07,.59,edge));
    float line=1.-smoothstep(.38,1.83,d);
    float bevel=dot(normalize(vec2(dFdx(d),dFdy(d))+vec2(1e-6)),vec2(.36,.93));
    ink=mix(ink,mix(high*.69,vec3(1.,1.,.966),.52+.48*bevel),line*mask*.88);
    float spark=exp(-pow(abs(plane.x+plane.y*.42-(now-378.)*26.)/89.,2.));
    ink+=vec3(.14,.16,.16)*spark*mask;
    ink*=.74+.26*abs(cos(vel.y)*cos(vel.z));
    ink=mix(ink*.73+shot*.24,ink,mask);
    pixel=vec4(mix(bg,ink,power),1.);
}
