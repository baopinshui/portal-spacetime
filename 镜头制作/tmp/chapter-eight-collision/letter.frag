#version 330
in vec3 world;
in vec3 normal;
in vec2 uv;
flat in float front;
uniform sampler2D sdf;
#include shadow
out vec4 color;
void main(){
    if(pass==1){color=vec4(1.);return;}
    vec3 V=normalize(eye-world);
    vec3 L=normalize(vec3(-.55,-.83,.64));
    vec3 N=normalize(normal);
    vec3 rgb;
    if(front>.99){
        float d=texture(sdf,uv).r;
        vec2 g=vec2(dFdx(d),dFdy(d));
        float shine=dot(normalize(g+vec2(1.e-6)),vec2(.50,.866));
        float edge=1.-smoothstep(.45,2.05,d);
        rgb=vec3(.986,.982,.954)*(.991-.024*uv.y)+edge*(.139*shine-.060);
    }else{
        float gray=.19+.40*max(dot(N,L),0.)+.10*abs(N.x);
        rgb=vec3(.87,.93,1.)*gray+.09*(1.-max(0.,dot(V,N)));
    }
    if(eye.x>2000. && front<.99) rgb+=vec3(.64,.63,.59)*max(0.,dot(N,normalize(eye-vec3(0.,500.,600.))));
    color=vec4(rgb*shade(world,N),1.);
}
