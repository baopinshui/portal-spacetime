#version 330
in vec2 faceNormal;
in float depth;
in float vertical;
uniform float glyph;
out vec4 pixel;
void main(){
    vec3 low=glyph<4.5?vec3(.78,.209,.022):vec3(.014,.366,.675);
    if(glyph<2.5)low=vec3(.707,.453,.255);
    float lit=.60+.32*faceNormal.x-.15*faceNormal.y;
    float stripe=.31*exp(-50.*abs(depth-.90))+.55*exp(-16.*depth);
    float surface=.68+.29*cos(6.*vertical);
    vec3 steel=low*lit*(surface-.28*depth)+stripe*(low+vec3(.15));
    pixel=vec4(steel,1.);
}
