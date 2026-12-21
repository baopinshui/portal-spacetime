// Signed meridian distance crosses the seam continuously from sheet to throat.
// xy are simulated metres. uv.y is the material meridian on the folded wall.
uniform vec4 inkPose,inkRadial,inkFrame;
uniform vec4 inkShape;
uniform float useSurfaceInk,inkPass;
float inkTriangle(vec2 p, float apex, float base, float width) {
    vec2 edge=normalize(vec2(base-apex,-width));
    float sd=max(dot(vec2(abs(p.x),p.y-apex),edge),p.y-base);
    float aa=max(.55*fwidth(sd),.000001);
    return 1.-smoothstep(-aa,aa,sd);
}
vec4 receiverInk(vec2 xy, float meridianUV, bool wall, float sheetSign) {
    float R=inkShape.x,a=inkShape.y,h=inkShape.z;
    vec2 radial=inkRadial.xy,tangent=vec2(-radial.y,radial.x);
    vec2 spine=vec2(clamp(xy.x,-R,R),0.);
    vec2 d=xy-spine;
    vec2 surfaceRadial;
    float meridian;
    if(wall){
        float span=4.*stock.x+6.283185307;
        float u=uv.x*span;
        surfaceRadial=vec2(0.,-1.);
        if(u>=stock.x && u<stock.x+3.141592654){
            float az=u-stock.x-1.570796327;
            surfaceRadial=vec2(cos(az),sin(az));
        }else if(u>=stock.x+3.141592654 && u<3.*stock.x+3.141592654){
            surfaceRadial=vec2(0.,1.);
        }else if(u>=3.*stock.x+3.141592654 && u<3.*stock.x+6.283185307){
            float az=u-3.*stock.x-1.570796327;
            surfaceRadial=vec2(cos(az),sin(az));
        }
        meridian=(.5-meridianUV)*3.141592654*h;
    }else{
        surfaceRadial=length(d)>0.?normalize(d):radial;
        meridian=sheetSign*(1.570796327*h+length(d)-a);
        if(h==0. && sheetSign*inkRadial.w<0.)return vec4(0.);
    }
    vec2 delta=vec2(dot(xy-inkPose.xy,tangent),meridian-inkPose.z);
    vec2 forward=inkFrame.xy,side=vec2(forward.y,-forward.x);
    vec2 p=vec2(dot(delta,side),dot(delta,forward))/.66;
    float coverage=inkTriangle(p,0.,.18,.21)*inkFrame.z*step(.25,dot(surfaceRadial,radial));
    return vec4(mix(vec3(.055,.072,.078),vec3(.98,.93,.78),inkTriangle(p,.04,.155,.143)),coverage);
}
