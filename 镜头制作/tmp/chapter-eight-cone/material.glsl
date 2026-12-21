      if(material!=19){
        color=vec4(paper,1.);return;
      }
      // The drawing is geometry in the same light and depth buffer, on top of the unrolled piece.
      albedo*=.993+.014*noisePaper(p.xy*26.);
      gloss=10.;spec=.014;
      float x=dot(world.xy-vec2(0.,stock.w+1.57079632679*stock.y),normalize(vec2(.08,-1.13)))/roomScale-.65;
      float w=mix(mix(2.16,.96,s),4.66666667,observer.w);
      vec2 chart=vec2((x/w+1.)*8.,s*7.);
      vec2 pixel=max(fwidth(chart),vec2(.00001)),dist=abs(fract(chart+.5)-.5);
      vec2 lines=1.-smoothstep(vec2(.026)-pixel*.48,vec2(.032)+pixel*.55,dist);
      float strength=(1.-smoothstep(.0,1.,observer.z))*.46;
      albedo=mix(albedo,vec3(.335,.281,.232),strength*max(lines.x,lines.y));
    }
    if(material==20) {gloss=10.;spec=.014;}
    if(material==21||material==22){
       color=texture(passageImage,gl_FragCoord.xy/sceneSize);
       return;
    }
    if(material==23){
      float direct,shine;areaLight(n,v,18.,direct,shine);
      vec3 fill=vec3(.81,.88,1.)*(.38+.23*max(n.z,0.));
      vec3 radiance=pow(albedo,vec3(2.2))*(fill+vec3(1.,.80,.58)*1.23*direct)+vec3(1.,.76,.5)*shine*.035;
      color=vec4(pow(1.-exp(-1.08*radiance),vec3(1./2.2)),1.);return;
    }