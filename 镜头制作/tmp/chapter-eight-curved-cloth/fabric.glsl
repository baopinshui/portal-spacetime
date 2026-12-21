    if(material==42||material==43||material==44||material==45){
      if(dot(v,n)<0.)n=-n;
      if(material==42||material==43){
        vec2 grid=uv*(material==42?vec2(24.,12.):vec2(10.,10.));
        vec2 band=abs(fract(grid+.5)-.5);
        vec2 width=max(fwidth(grid),vec2(.0001));
        vec2 line=1.-smoothstep(vec2(.009)-width*.48,vec2(.010)+width*.55,band);
        float fres=pow(1.-abs(dot(n,v)),2.);
        albedo=mix(albedo,vec3(.77,.945,.98),.42*max(line.x,line.y));
        albedo+=.12*fres;
        if(material==43)albedo=mix(albedo,vec3(.65,.89,.95),.68*smoothstep(.985,.997,length(uv*2.-1.)));
        gloss=44.;spec=.135;
      }
      if(material==45){gloss=32.;spec=.18;}
      if(material==44){
        vec2 grid=uv*10.,width=max(fwidth(grid),vec2(.0001));
        vec2 band=abs(fract(grid+.5)-.5);
        vec2 line=1.-smoothstep(vec2(.017)-width*.48,vec2(.017)+width*.52,band);
        float trim=min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y));
        float AA=max(fwidth(trim),.0001);
        vec3 warp=vec3(.52,.245,.077);
        albedo=mix(albedo,warp,.61*max(line.x,line.y));
        albedo=mix(albedo,vec3(.78,.32,.061),1.-smoothstep(.014-AA,.014+AA,trim));
        albedo=mix(albedo,vec3(.6,.26,.07),1.-smoothstep(.0015-AA,.0015+AA,abs(trim-.023)));
        vec2 weft=uv*6.283185*155.;
        albedo*=.989+.04*noisePaper(uv*5.)+.023*dot(sin(weft),1.-smoothstep(vec2(1.3),vec2(3.14),fwidth(weft)));
        spec=.022;gloss=7.;
      }
    }
