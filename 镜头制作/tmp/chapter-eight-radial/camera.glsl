uniform mat3 view;
uniform vec3 eye;
uniform int pass;
const vec3 sun=vec3(-.48,-.63,1.);
const vec2 filmplane=vec2(1590.,1192.5);
vec4 project(vec3 w){
    if(pass==1)return vec4((w.xy-w.z*sun.xy)/filmplane,-w.z/2700.,1.);
    vec3 p=view*(w-eye);
    float d=-p.z;
    const float zn=3.,zf=6000.;
    return vec4(p.xy*focal/vec2(960.,540.),((zf+zn)*d-2.*zf*zn)/(zf-zn),d);
}
