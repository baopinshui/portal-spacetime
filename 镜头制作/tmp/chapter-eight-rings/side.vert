#version 330
in vec3 position;
in vec2 normal;
uniform float thickness;
uniform float glyph;
uniform vec2 center;
out vec2 faceNormal;
out float depth;
out float vertical;
void main(){
    float head=1.-step(2.5,glyph);
    float s=position.z*thickness*mix(.034,.012,head);
    vec2 front=center+position.xy;
    vec2 delta=vec2(-front.x,686.-front.y);
    vec2 p=front+delta*s;
    float z=mix(.633,.66,head)+s*.633+.0003;
    gl_Position=vec4(p/vec2(960.,540.),(z-.72)*1.9,1.);
    faceNormal=normal;
    depth=position.z;
    vertical=position.y/300.+.5;
}
