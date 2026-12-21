#version 330
in vec3 corner;
in vec3 cut;
in vec3 normal;
in vec3 centre;
in vec3 extent;
in vec4 rect;
in vec3 ex;
in vec3 ey;
in vec3 ez;
in float flight;
uniform float focal;
uniform float lip;
out vec3 norm;
out vec3 point;
out vec3 local;
flat out vec3 face;
flat out vec4 bounds;
flat out float travel;
void main(){
    mat3 pose=mat3(ex,ey,ez);
    vec3 pos=extent*corner + lip*cut;
    point=pose*pos+centre;
    local=pos/extent;
    norm=pose*normal;
    face=normal;
    bounds=rect;
    travel=flight;
    float d=focal-point.z;
    const float nearZ=5.,farZ=3000.;
    gl_Position=vec4(point.xy*focal/vec2(960.,540.),((farZ+nearZ)*d-2.*farZ*nearZ)/(farZ-nearZ),d);
}
