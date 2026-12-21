  if(kind==1){
    // Table coordinates, with the paper's long dimension horizontal at the
    // overhead pose. Ink is part of the stock material in every view.
    vec2 q=vec2(stock.w+1.57079632679*stock.y-world.y,world.x);
    float rightMouth=mouthInk.x,split=mouthInk.w;
    float delta=1.08,u=clamp(((q.x-rightMouth)/delta-.2)/.8,0.,1.);
    float f=1.-u*u*u*(10.+u*(-15.+6.*u));
    float fp=-30.*u*u*(1.-u)*(1.-u)/.8;
    float fpp=-60.*u*(1.-u)*(1.-2.*u)/(.8*.8);
    float v2=mouthInk.y*mouthInk.y,D=1.-v2*f*(1.-f);
    float pressure=-(2.*mouthInk.z*fp-v2*D*fpp-.5*v2*v2*(1.-2.*f)*fp*fp)/(2.*D*D);
    float aa=max(.0003,fwidth(q.y)),support=1.-smoothstep(.91-aa,.91+aa,abs(q.y));
    vec3 cold=vec3(.20,.34,.68),hot=vec3(.86,.29,.18);
    paper=mix(paper,pressure<0.?cold:hot,support*.83*(1.-exp(-abs(pressure)*1.35)));
    vec3 black=vec3(.063,.070,.078),orange=vec3(.93,.48,.066),blue=vec3(.045,.43,.80);
    float px=max(.0004,fwidth(q.x)*.60);
    for(int i=0;i<2;i++){
      float x=q.x-(i==0?-1.36:rightMouth);
      for(int j=0;j<2;j++){
        float dx=x-(j==0?-1.:1.)*.0255*split;
        float d=length(vec2(dx,max(abs(q.y)-.90,0.)));
        paper=mix(paper,mix(black,j==0?orange:blue,split),1.-smoothstep(.014-px,.014+px,d));
      }
    }
    vec2 keyUV=(q-vec2(-.66,-1.48))/vec2(1.32,.245);
    if(bandKey>0.&&all(greaterThanEqual(keyUV,vec2(0.)))&&all(lessThanEqual(keyUV,vec2(1.)))){
      vec4 key=texture(inkKey,vec2(keyUV.x,1.-keyUV.y));
      paper=mix(paper,key.rgb,bandKey*key.a);
    }
  }
