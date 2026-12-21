#version 330
uniform sampler2D avgImage;
uniform float gleam;
in vec2 uv;
out vec4 frag;
void main(){
    vec3 rgb=textureLod(avgImage,uv,0.).rgb;
    vec3 haze=vec3(0.);
    vec3 aura=vec3(0.);
    if(gleam>0.){
        for(int i=0;i<12;++i){
            float t=6.2831853*(float(i)+.25)/12.;
            vec2 offset=vec2(cos(t),sin(t))/vec2(1920.,1080.);
            haze+=textureLod(avgImage,uv+offset*(8.+float(i%4)*5.),4.).rgb;
            aura+=textureLod(avgImage,uv+offset*(35.+float(i%3)*21.),5.).rgb;
        }
        haze=max(vec3(0.),haze/12.-vec3(.027));
        aura=max(vec3(0.),aura/12.-vec3(.027));
    }
    vec3 light=gleam*(haze*.093+aura*.096);
    vec3 col=pow(max(vec3(0.),rgb),vec3(1./1.5));
    frag=vec4(col+light*(1.-col),1.);
}
