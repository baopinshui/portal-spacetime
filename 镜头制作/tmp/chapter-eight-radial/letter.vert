#version 330
uniform mat3 orient;
uniform vec3 pose;
uniform float focal;
#include camera
uniform float scale;
in vec3 p;
in vec3 n;
out vec3 world;
out vec3 normal;
out vec2 uv;
flat out float front;
void main(){
    world=orient*p+pose;
    normal=orient*n;
    uv=p.xy/scale/vec2(1920.,1080.)+.5;
    front=n.z;
    gl_Position=project(world);
}
