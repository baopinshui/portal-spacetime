 if(study.x>.5){
    if(abs(h.p.z-tableZ)<.001)c*=shadowAt(g,h.p)*shadowAt(other,h.p);
    float back=length(h.p-origin);
    float stop=portal?depth:back;
    float front=max(gridRay(g,eye,dir,stop,px,0.),gridRay(other,eye,dir,stop,px,0.));
    float farSide=portal?max(gridRay(g,origin,rd,back,px,depth*scaleRay),gridRay(other,origin,rd,back,px,depth*scaleRay)):0.;
    vec3 wire=mix(vec3(.938,.992,.971),vec3(1.,.762,.42),.87*study.y);
    float gain=1.-.38*study.z;
    c=mix(c,wire,gain*farSide);
    if(portal)c=mix(c,vec3(.44,.99,.74),.77*study.z);
    c=mix(c,wire,front*gain);
    c=mix(c,vec3(1.,.823,.446),rim);
 }
