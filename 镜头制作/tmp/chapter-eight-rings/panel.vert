#version 330
in vec4 iBox;
in vec4 iInfo;
in vec4 iGlyph;
in vec4 iFx;
uniform float zoom;
uniform vec3 cam;
flat out vec2 origin;
out vec2 uv;
out vec2 plane;
out vec2 letter;
flat out vec4 info;
flat out vec4 vel;
flat out vec2 dim;
void main(){
    vec2 corner=vec2(gl_VertexID%2,gl_VertexID/2)-0.5;
    float id=iInfo.z;
    vec2 q=corner*iBox.zw;
    vec3 p=vec3(q,0.);
    if(id>=0.){
        vec3 c=cos(iFx.yzw), s=sin(iFx.yzw);
        p.xz=mat2(c.x,-s.x,s.x,c.x)*p.xz;
        p.yz=mat2(c.y,s.y,-s.y,c.y)*p.yz;
        p.xy=mat2(c.z,s.z,-s.z,c.z)*p.xy;
    }
    float z=iInfo.x*(1.+p.z/2230.);
    plane=iBox.xy+p.xy;
    vec2 ndc=(plane-cam.xy*vec2(24.,13.5))*zoom/vec2(960.,540.);
    gl_Position=vec4(ndc*iInfo.x, (z-0.72)*1.9*z,z);
    uv=corner+0.5;
    dim=iBox.zw;
    letter=vec2(iInfo.w,iGlyph.x)+0.5+corner*iGlyph.yz;
    info=vec4(id,iInfo.y,iGlyph.w,iInfo.x);
    origin=vec2(gl_InstanceID%80,gl_InstanceID/80)-vec2(39.5);
    vel=iFx;
}
