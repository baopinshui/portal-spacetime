#version 300 es
precision highp float;
layout(location=0) in vec3 indexUV;
uniform highp sampler2D field;
uniform vec3 right,up,forward,cam;
uniform float scale,hand,tanHalf,delta;
uniform float mouthX;
out vec3 world;
out vec2 uv;
out float stress;
void main(){
    int node=int(indexUV.x);
    vec4 data=texelFetch(field,ivec2(node%256,node/256),0);
    stress=data.w;
    uv=indexUV.yz;
    // Same material label at both mouths. The preserved 3D orientation
    // reverses X and the normal together. The mouth chart remains continuous.
    world=vec3(mouthX,0.,0.)+scale*vec3(hand*data.x,data.y,-hand*data.z);
    vec3 v=world-cam;
    float d=dot(v,forward);
    gl_Position=vec4(dot(v,right)/tanHalf,dot(v,up)*(16./9.)/tanHalf,d-.18,d);
}
