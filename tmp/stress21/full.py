from pathlib import Path
p=Path('tmp/stress21/desk.html')
s=p.read_text(encoding='utf-8')
start=s.index('  if(kind==2 && stressGain>0.){')
end=s.index('  if(trails.w>0.',start)
s=s[:start]+'''  if(stressGain>0.){
    // Both sheets and the two cylindrical faces have K=0.
    float minusKrel=0.;
    if(kind==2){
      float per=4.*R+2.*3.14159265, s=per*uv.x;
      float capDist=max(min(s-R,R+3.14159265-s),min(s-3.*R-3.14159265,3.*R+2.*3.14159265-s));
      float co=sin(3.14159265*uv.y);
      float aa=max(.5*fwidth(s),.000001);
      float coverage=smoothstep(-aa,aa,capDist);
      // Blend the two materials across a single pixel at their common edge.
      vec3 zeroInk=texelFetch(stressPalette,ivec2(0,0),0).rgb;
      minusKrel=co*(1.-h)/(1.-h*co);
      int index=int(floor(minusKrel*255.+.5));
      vec3 ink=mix(zeroInk,texelFetch(stressPalette,ivec2(index,0),0).rgb,coverage);
      paper=mix(paper,ink*(.30+.78*shade)+vec3(max(shade-.67,0.)*.14+.32*grain),stressGain);
    }else{
      vec3 ink=texelFetch(stressPalette,ivec2(0,0),0).rgb;
      paper=mix(paper,ink*(.30+.78*shade)+vec3(max(shade-.67,0.)*.14+.32*grain),stressGain);
    }
  }
'''+s[end:]
s=s.replace('    float minusKrel=0.;','    vec3 ink=texelFetch(stressPalette,ivec2(0,0),0).rgb;').replace('      vec3 zeroInk=texelFetch(stressPalette,ivec2(0,0),0).rgb;\n','').replace('      minusKrel=co','      float minusKrel=co').replace('vec3 ink=mix(zeroInk,','ink=mix(ink,')
a=s.index('      paper=mix(paper,ink*',start);b=s.index('  if(trails.w',a)
s=s[:a]+'''    }
    paper=mix(paper,ink*(.30+.78*shade)+vec3(max(shade-.67,0.)*.14+.32*grain),stressGain);
  }
'''+s[b:]
p.write_text(s,encoding='utf-8')
p=Path('tmp/stress21/render.cjs');p.write_text(p.read_text(encoding='utf-8-sig').replace("'jet.mp4'","'full-jet.mp4'"),encoding='utf-8')
p=Path('tmp/stress21/finish.py');p.write_text(p.read_text(encoding='utf-8-sig').replace("'jet.mp4'","'full-jet.mp4'"),encoding='utf-8')
