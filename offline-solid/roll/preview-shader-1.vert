#version 300 es
precision highp float;precision highp int;layout(location=0)in vec3 q;layout(location=1)in float scalar;layout(location=2)in vec3 material;layout(location=3)in vec3 bary;uniform int mode;uniform float t;uniform float radius;uniform float gammaC;uniform float spin;uniform bool roll;uniform vec3 center;uniform vec3 rightV;uniform vec3 upV;uniform vec3 depthV;uniform vec2 extent;
vec3 world(vec3 q){if(mode==0)return vec3(q.xy,-q.z);if(mode==2)return vec3(q.xy,.3-0.18849555921538758-q.z);float an=spin*t*gammaC,c=cos(an),s=sin(an);if(roll)return vec3(-c*q.x-s*q.y,-s*q.x+c*q.y,.3+q.z-0.18849555921538758);float x=radius+q.x,z=gammaC*(.3+q.z-0.18849555921538758);return vec3(c*x-s*z,q.y,-s*x-c*z);}
vec4 projection(vec3 p){p-=center;return vec4(dot(p,rightV)/extent.x,dot(p,upV)/extent.y,-dot(p,depthV)/100.,1.);}
out vec3 wp;out vec3 mat;out vec3 bar;out float val;out float throat;
void main(){wp=world(q);mat=material;bar=bary;val=scalar;throat=q.z;gl_Position=projection(wp);}