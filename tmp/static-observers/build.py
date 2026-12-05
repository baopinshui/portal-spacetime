from pathlib import Path
import re
d=Path('tmp/static-observers');prev=Path('tmp/metric-orbit')
h=(prev/'desk.html').read_text(encoding='utf8')
h=h.replace('uniform float strokeFade,diagramRelief,gridStrength;', 'uniform vec4 trails;uniform float strokeFade,diagramRelief,gridStrength;').replace("gridStrength observer'.split","gridStrength observer trails'.split")
h=h.replace('gl.uniform4fv(U.observer,s.observer', 'gl.uniform4fv(U.trails,s.trails??[-1,-1,-1,0]);gl.uniform4fv(U.observer,s.observer')
q=h.index('  color=vec4(paper,1.);',h.index('if(kind==2 && observer.y>0.)'))
h=h[:q]+'''  if(trails.w>0. && local.y<0. && abs(local.x)<R && (kind==2 || (kind==1 && local.y<=-1.))){
    float len=3.14159265*h;
    // Signed developed distance is continuous from the lower sheet over the
    // straight cylindrical wall to the upper sheet. A straight line in this
    // chart is an intrinsic geodesic even as the paper bends.
    float sigma=kind==2?h*atan(max(0.,local.y+1.),-local.z):(local.z<0.?local.y+1.:len-1.-local.y);
    vec2 p=vec2(local.x,sigma),start=vec2(.36,len+.84),finish=vec2(1.08,.32),v=finish-start;
    float along=dot(p-start,v)/dot(v,v),aa=max(.7*length(fwidth(p)),.001);
    // Paint the longest trail first so each head stays visible on the same path.
    for(int i=2;i>=0;i--){
      float progress=trails[i];if(progress<0.)continue;
      vec2 closest=start+clamp(along,0.,progress)*v;
      float r=length(p-closest),dotRadius=length(p-start-progress*v);
      float head=1.-smoothstep(.033-aa,.033+aa,dotRadius);
      vec3 dye=i==0?vec3(.88,.17,.20):(i==1?vec3(.96,.68,.09):vec3(.06,.55,.92));
      paper=mix(paper,vec3(.16,.20,.20),trails.w*(1.-smoothstep(.020-aa,.020+aa,r)));
      paper=mix(paper,dye,trails.w*max(head,1.-smoothstep(.015-aa,.015+aa,r)));
    }
  }
'''+h[q:];(d/'desk.html').write_text(h,encoding='utf8')
s=(prev/'render.cjs').read_text(encoding='utf8');s=re.sub("await ev\\('loadLabels.*?;",'',s)
s=s.replace('length:667','length:464').replace('[0,62,120,220,271,467,666]','[0,42,80,120,190,257,301,346,383,431,463]')
(d/'render.cjs').write_text(s,encoding='utf8')
name='第一节_静态观者与三种测地线.mp4'
r=(prev/'place.jsx').read_text(encoding='utf-8-sig').replace('13715,end=14382','14382,end=14846').replace('第一节_完整曲面与超静态度规环绕.mp4',name).replace('均匀时间_基线修正','超静态度规环绕_句末渐隐')
(d/'place.jsx').write_text(r,encoding='utf-8-sig')
r=(prev/'encode.py').read_text(encoding='utf-8-sig').replace('tmp/metric-orbit','tmp/static-observers').replace('667','464').replace('666','463').replace('第一节_完整曲面与超静态度规环绕.mp4',name);(d/'encode.py').write_text(r,encoding='utf8')
r=(prev/'proof.jsx').read_text(encoding='utf-8-sig').replace('tmp/metric-orbit/pr','tmp/static-observers/pr');r=re.sub(r'var frames=\[.*?\]','var frames=[13986,14357,14370,14381,14382,14576,14646,14718,14776,14841]',r);(d/'proof.jsx').write_text(r,encoding='utf-8-sig')
