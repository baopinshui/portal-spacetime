from pathlib import Path
p=Path('tmp/cone-development/patch.js')
s=p.read_text(encoding='utf-8-sig')
s=s.replace("function path(impact,e){","function path(impact,e,whole){\n    const endBeta=whole?-pi/2:0;")
s=s.replace("if(next[2]<0)frac=Math.min(frac,q[2]/(q[2]-next[2]));","if(next[2]<endBeta)frac=Math.min(frac,(q[2]-endBeta)/(q[2]-next[2]));")
s=s.replace("const isolate=smooth(n,76,117)","const isolate=.72*smooth(n,76,112)+.28*smooth(n,140,162)")
s=s.replace("function surface(r,g){","function surface(r,g,other=false){")
s=s.replace("return world(v3.map((x,i)=>x+tip[i]));","if(other)v3[1]*=-1;\n      return world(v3.map((x,i)=>x+tip[i]));")
s=s.replace("const rings=Array.from","function drawSheet(other){\n    const rings=Array.from")
s=s.replace("const r=R0*j/rows,p=surface(r,g);","const r=R0*j/rows,p=surface(r,g,other);")
s=s.replace("const tan=sub(surface(Math.max(r,.001),g+.0002),surface(Math.max(r,.001),g-.0002)),normal=unit(cross(sub(surface(r+.0001,g),p),tan));","const tan=sub(surface(Math.max(r,.001),g+.0002,other),surface(Math.max(r,.001),g-.0002,other)),normal=unit(cross(sub(surface(r+.0001,g,other),p),tan));")
s=s.replace("tone=Math.abs(g)<=pi/2?", "tone=other?[.41,.47,.50]:Math.abs(g)<=pi/2?")
s=s.replace("addLine(angles.map(g=>surface(R0,g)),3.8,[.8,.88,.80],.00035);","addLine(angles.map(g=>surface(R0,g,other)),3.8,other?[.56,.64,.63]:[.8,.88,.80],.00035);\n    }\n    const secondOpacity=1-smooth(n,137,160);\n    if(secondOpacity>0)drawSheet(true);\n    const secondary=verts.length/9;\n    drawSheet(false);")
s=s.replace("const line=path(impact,e),wanted=draw*.45,points=[];","const line=path(impact,e,false),wanted=draw*.52,points=[];")
needle="    const cp=project(center);"
s=s.replace(needle,"""    const mainEnd=verts.length/9;
    if(secondOpacity>0)for(const impact of [-.041,.041]){
      const pts=path(impact,e,true).filter(q=>Math.abs(q[1])>half && q[2]<=draw*.52).map(q=>surface(q[0],Math.sign(q[1])*(2*half-Math.abs(q[1])),true));
      if(pts.length>1){addLine(pts,9,[.16,.25,.25],.00065);addLine(pts,5.4,[.98,.96,.82],.00093);}
    }
    const extraEnd=verts.length/9, hiddenRuns=[];
    for(const impact of [-.041,.041]){
      const ray=path(impact,e,false);
      let run=[];
      for(const q of ray){
        if(q[2]<draw*.52 && Math.floor(q[2]/.007)%2===0){run.push(surface(q[0],q[1]));continue;}
        if(run.length>1)hiddenRuns.push(run);run=[];
      }
      if(run.length>1)hiddenRuns.push(run);
    }
    for(const run of hiddenRuns)addLine(run,3.5,[.82,.86,.75],.0010);
    const dashEnd=verts.length/9;
"""+needle)
s=s.replace("gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(verts),gl.DYNAMIC_DRAW);gl.drawArrays(gl.TRIANGLES,0,verts.length/9);\n    ctx.globalAlpha=alpha;ctx.drawImage(glc,0,0);","""gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(verts),gl.DYNAMIC_DRAW);
    function paint(both){
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.depthFunc(gl.LEQUAL);
      gl.drawArrays(gl.TRIANGLES,both?0:secondary,(both?extraEnd:mainEnd)-(both?0:secondary));
      gl.depthFunc(gl.GREATER);gl.depthMask(false);gl.drawArrays(gl.TRIANGLES,extraEnd,dashEnd-extraEnd);gl.depthMask(true);
      gl.depthFunc(gl.LEQUAL);gl.drawArrays(gl.TRIANGLES,dashEnd,verts.length/9-dashEnd);
    }
    if(secondOpacity===1||secondOpacity===0){paint(secondOpacity===1);ctx.globalAlpha=alpha;ctx.drawImage(glc,0,0);}
    else{
      const base=document.createElement('canvas');base.width=W;base.height=H;
      const bc=base.getContext('2d');bc.drawImage(ctx.canvas,0,0);paint(true);bc.drawImage(glc,0,0);
      paint(false);ctx.globalAlpha=1;ctx.drawImage(glc,0,0);ctx.globalAlpha=secondOpacity;ctx.drawImage(base,0,0);
    }""")
p.write_text(s,encoding='utf8')
# Keep the desk underneath the fading isolation layer until the second half separates.
p=Path('tmp/cone-development/orbit.js')
p.write_text(p.read_text(encoding='utf-8-sig').replace('n<=117','n<=162'),encoding='utf8')
