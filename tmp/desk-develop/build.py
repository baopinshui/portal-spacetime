from pathlib import Path
d=Path('tmp/desk-develop');base=Path('tmp/desk-half')
h=(base/'desk.html').read_text(encoding='utf8')
def once(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
once('uniform bool upperPart,downward;', 'uniform bool upperPart,downward,patch;\nuniform float flatten;')
once('uniform float ink,fold,paperLift;', 'uniform float ink,fold,paperLift,ghost,flatten;\nuniform bool patch;')
once('    if(kind==3)world+=.0012*N', '''    if(patch && flatten>0.){
      // Arc length is the material coordinate; decrease curvature without changing length.
      float hh=stock.y, sigma=kind==2?chart.y*3.14159265*hh:(chart.x+.64*chart.y)/length(vec2(1.,.64))-1.12;
      float ds=sigma-1.57079632679*hh, halfAngle=.5*(1.-flatten)*ds/hh;
      float sinc=abs(halfAngle)<.001?1.-halfAngle*halfAngle/6.:sin(halfAngle)/halfAngle;
      vec2 delta=-ds*sinc*vec2(sin(halfAngle),cos(halfAngle));
      float beta=.61*flatten;mat2 tilt=mat2(cos(beta),sin(beta),-sin(beta),cos(beta));
      world=vec3(position.x,vec2(-1.+hh,.045)+tilt*delta+flatten*vec2(.14,.14));
      N=vec3(0.,tilt*vec2(cos(2.*halfAngle),-sin(2.*halfAngle)));
    }
    if(kind==3)world+=.0012*N''')
once('    if(kind==1 && build.x>0.', '''    if(kind!=0 && !patch && ghost<1.){
      vec2 q=floor(gl_FragCoord.xy);float threshold=fract(52.9829189*fract(dot(q,vec2(.06711056,.00583715))));
      if(threshold>=ghost)discard;
    }
    if(kind==1 && build.x>0.''')
once('coverage*.97*smoothstep','(patch?1.:ghost)*coverage*.97*smoothstep')
once('cavity=.26*sin(3.14159265*uv.y)+.414*inner;', 'cavity=(.26*sin(3.14159265*uv.y)+.414*inner)*(patch?1.-flatten:1.);')
once('color=vec4(paper,1.);','color=vec4(paper,patch?1.:ghost);')
once("upperPart paperLift downward'.split","upperPart paperLift downward flatten ghost patch'.split")
once('gl.uniform1i(U.downward,s.downward?1:0);','''const ghost=s.ghost??1,flatten=s.flatten??0;
    gl.uniform1f(U.ghost,ghost);gl.uniform1f(U.flatten,flatten);gl.uniform1i(U.patch,0);
    gl.uniform1i(U.downward,s.downward?1:0);''')
once('const shadowKey=[s.downward,','const shadowKey=[ghost,flatten,s.downward,')
a=h.index('    function drawPaper(){if(!window.showPaper)');b=h.index('    gl.enable(gl.DEPTH_TEST);',a)
h=h[:a]+'''    // The near straight part of each rim is split at the perimeter seam.
    function drawRims(isPatch){
      if(s.arc<=0)return;
      gl.uniform1i(U.kind,2);gl.uniform1i(U.patch,isPatch?1:0);
      for(const [name,side] of [['upperRim',1],['lowerRim',0]]){
        gl.uniform1i(U.upperPart,side);
        const [first,count]=ranges[name],straight=2*28*6;
        if(isPatch){gl.drawArrays(gl.TRIANGLES,first,straight);gl.drawArrays(gl.TRIANGLES,first+count-straight,straight);}
        else gl.drawArrays(gl.TRIANGLES,first+straight,count-2*straight);
      }
    }
    function drawStock(){gl.uniform1i(U.patch,0);gl.uniform1i(U.kind,1);gl.drawArrays(gl.TRIANGLES,...ranges.sheet);drawRims(false);}
    function drawPaper(shadows){
      if(!window.showPaper)return;
      gl.bindVertexArray(paper.vao);
      if(ghost===1 || shadows){drawStock();drawRims(true);return;}
      drawRims(true);
      gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
      drawStock();gl.depthMask(true);gl.disable(gl.BLEND);
    }
'''+h[b:]
once('      drawPaper();','      drawPaper(true);')
once('    drawPaper();','    drawPaper(false);')
a=h.index('      gl.uniform1i(U.upperPart,1);gl.drawArrays(gl.TRIANGLES,...ranges.upperInk)');b=h.index('      gl.disable(gl.BLEND)',a)
h=h[:a]+'''      for(const [name,upper] of [['upperInk',1],['lowerInk',0]]){
        const [first,count]=ranges[name],plane=4*6,wall=count-plane;
        gl.uniform1i(U.upperPart,upper);gl.uniform1i(U.patch,0);
        gl.drawArrays(gl.TRIANGLES,upper?first:first+wall,plane);
        gl.uniform1i(U.patch,1);gl.drawArrays(gl.TRIANGLES,upper?first+plane:first,wall);
      }
'''+h[b:]
import re
h=re.sub(r'\bpatch\b','selectedStrip',h)
(d/'desk.html').write_text(h,encoding='utf8')
r=(base/'render.cjs').read_text(encoding='utf8')
a=r.index('const frames=');b=r.index('const end=',a)
r=r[:a]+'''const frames=check?[0,280,403,541,676,747,818,874,938,1004,1080,1130,1220,1290,1385,1480,1530,1575,1610,1675,1750,1850,1944]:Array.from({length:1945},(_,i)=>i);
'''+r[b:]
r=r.replace("'-crf','16'","'-crf','16','-force_key_frames','18.733333333'").replace("'downward.mp4'","'combined.mp4'")
(d/'render.cjs').write_text(r,encoding='utf8')

