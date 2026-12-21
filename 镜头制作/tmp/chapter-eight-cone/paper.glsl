    if(material>=13 && material<=18){
      vec3 view=v;
      if(dot(n,v)<0.)n=-n;
      bool collar=material==15||material==16||material==17;
      float X=sheetStock.x,Y=sheetStock.y,H=sheetStock.z;
      float guide=0.,rimEdge=0.,cavity=0.;
      vec2 tex;
      if(collar){
        // Four runs of 16 divisions, with the same pencil width as the original paper.
        vec2 grid=vec2((uv.x+1.)*8.,uv.y*7.),pixel=max(fwidth(grid),vec2(.00001));
        vec2 dist=abs(fract(grid+.5)-.5);
        vec2 lines=1.-smoothstep(vec2(.026)-pixel*.48,vec2(.032)+pixel*.55,dist);
        guide=build.w*.58*max(lines.x,lines.y);
        tex=vec2((uv.x+1.)*2.16,uv.y*sheetStock.w);
      }else{
        // Sheet coordinates follow the material through the hinge; it has no cut at its tangencies.
        tex=material==18?uv:vec2(uv.y,material==13?-X-uv.x:3.14159265*H+X+uv.x);
        float edgeDist=min(Y-abs(tex.x),min(tex.y+2.*X,3.14159265*H+2.*X-tex.y));
        rimEdge=.48*(1.-smoothstep(0.,max(.008,fwidth(edgeDist)),edgeDist));
      }
      /*STOCK_PAPER*/
      if(material!=17){color=vec4(paper,1.);return;}
      // Let the detached strip take on the material of the adjoining overhead diagram.
      albedo*=.993+.014*noisePaper(p.xy*26.);
      if(material==17){
        float key,sh;areaLight(n,v,10.,key,sh);
        vec3 mid=.5*(barA+barB);
        vec2 delta=(world.xy-mid.xy)/roomScale;
        float amb=.26+.23*max(n.z,0.)+.18*exp(-dot(delta,delta)*.015);
        vec3 rgb=pow(albedo,vec3(2.2))*(vec3(.81,.88,1.)*amb+vec3(.14,.20,.25)*max(dot(n,normalize(vec3(.5,-.45,.75))),0.)+vec3(1.,.80,.58)*1.23*key)+vec3(1.,.76,.50)*sh*.014;
        color=vec4(mix(paper,pow(vec3(1.)-exp(-rgb*1.08),vec3(1./2.2)),observer.z),1.);
        return;
      }
    }
    if(material==19){albedo*=.993+.014*noisePaper(p.xy*26.);gloss=10.;spec=.014;}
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