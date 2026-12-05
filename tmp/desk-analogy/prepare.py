from pathlib import Path
d=Path('tmp/desk-analogy');src=Path('tmp/desk-ab-packets')
s=(src/'desk.html').read_text('utf-8-sig')
s=s.replace('vertex(p,n,plain,copper,M.metal)','vertex(p,n,plain,copper,20)').replace('vertex(p,mul(section.tangent,sign),plain,copper,M.metal)','vertex(p,mul(section.tangent,sign),plain,copper,20)')
s=s.replace('  window.abMesh=function(frame){',(d/'gates.js').read_text('utf-8-sig')+'\n  window.abMesh=function(frame){')
s=s.replace('uniform float deskZ;uniform vec2 profileSize;', 'uniform float deskZ;uniform vec2 profileSize;uniform vec4 layoutPose;uniform vec3 layoutPivot;')
s=s.replace('if(kind==0)world.z+=deskZ;', '''if(kind==0){
    if(finish.w==20.||finish.w==12.)world=layoutPivot+layoutPose.xyz+layoutPose.w*(position-layoutPivot);
    if(finish.w==20.)surface.w=4.;
    world.z+=deskZ;
  }''')
s=s.replace('uniform sampler2D signatureInk;', 'uniform sampler2D signatureInk,portalAImage,portalBImage;')
s=s.replace('    if(material==12){','''    if(material==21||material==22){
      vec2 q=gl_FragCoord.xy/vec2(textureSize(portalAImage,0));
      color=material==21?texture(portalAImage,q):texture(portalBImage,q);return;
    }
    if(material==12){''')
s=s.replace("const names='signatureInk", "const names='layoutPivot layoutPose portalAImage portalBImage signatureInk")
s=s.replace('  const colors=Uint8Array.from','''  const gateBuffer=geometryBuffer(gl,true), images=[],gateState={k:-1,solid:0,count:0};
  for(let i=0;i<2;i++){
    gl.activeTexture(gl.TEXTURE8+i);const tex=gl.createTexture();images.push(tex);gl.bindTexture(gl.TEXTURE_2D,tex);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,1920,1080,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.uniform1i(i?U.portalBImage:U.portalAImage,8+i);
  }
  gl.activeTexture(gl.TEXTURE0);
  const colors=Uint8Array.from''',1)
mark='    const cam=(()=>{'
s=s.replace(mark,'''    const layout=window.table,grp=layout?layout.group:[0,0,1];
    const sx=.08/Math.hypot(.08,1.13),sy=-1.13/Math.hypot(.08,1.13);
    gl.uniform3f(U.layoutPivot,0,g.Y+Math.PI*g.h/2,.026*desk.scale);
    gl.uniform4f(U.layoutPose,desk.scale*(sx*grp[0]-sy*grp[1]),desk.scale*(sy*grp[0]+sx*grp[1]),0,grp[2]);
    if(layout&&gateState.k!==window.tableFrame){
      const m=window.gateMesh(layout);gateState.k=window.tableFrame;gateState.solid=m.solid;gateState.count=m.all.length/12;
      gl.bindBuffer(gl.ARRAY_BUFFER,gateBuffer.buffer);gl.bufferData(gl.ARRAY_BUFFER,m.all,gl.STREAM_DRAW);
    }
'''+mark)
s=s.replace('const shadowKey=[isolated,','const shadowKey=[window.tableFrame,isolated,')
s=s.replace('gl.drawArrays(gl.TRIANGLES,...desk.casters);','gl.drawArrays(gl.TRIANGLES,...desk.casters);if(gateState.solid){gl.bindVertexArray(gateBuffer.vao);gl.drawArrays(gl.TRIANGLES,0,gateState.solid);}')
s=s.replace("    if(window.chPass!=='bare')drawPaper();","""    if(gateState.count){
      gl.bindVertexArray(gateBuffer.vao);gl.uniform1i(U.kind,0);
      gl.drawArrays(gl.TRIANGLES,0,window.portalPass?gateState.solid:gateState.count);
    }
    if(window.chPass!=='bare')drawPaper();""")
s=s.replace('    return canvas;\n  };\n}\nlet renderer;', '''    if(window.portalPass){
      const i=window.portalPass-1;gl.activeTexture(gl.TEXTURE8+i);gl.bindTexture(gl.TEXTURE_2D,images[i]);
      gl.copyTexSubImage2D(gl.TEXTURE_2D,0,0,0,0,0,width,height);gl.activeTexture(gl.TEXTURE0);
    }
    return canvas;
  };
}
let renderer;''')
(d/'desk.html').write_text(s,'utf8')
s=(src/'composite.js').read_text('utf-8-sig')
a=s.index('  window.renderFilm=k=>{');b=s.index('    const state=window.abReadings',a)
s=s[:a]+'''  window.renderFilm=j=>{
    const k=698,view=orbit(k),layout=tableState(j),fade=1-smooth(j,0,43);
    window.tableFrame=j;window.table=layout;window.abFrame=k;
    if(layout.open>.002){
      for(let i=0;i<2;i++){
        const dest=layout.gates[1-i],n=dest.n;
        window.introCam={eye:layout.map(view.eye,i),target:layout.map(view.target,i),fov:view.fov};
        window.exitCut=[...n,-geom.dot(n,dest.c)];window.portalPass=i+1;
        PortalPaperRender.frame(1920,1080,story);
      }
    }
    window.exitCut=null;window.portalPass=0;window.introCam=view;
    ctx.globalAlpha=1;ctx.drawImage(PortalPaperRender.frame(1920,1080,story),0,0);
    if(fade===0)return film.toDataURL('image/jpeg',.971).split(',')[1];
'''+s[b:]
s=s.replace('function project(p){','''function project(original){
    const [dx,dy,size]=window.table.group;
    const p=[dx+original[0]*size,dy+original[1]*size,.026+(original[2]-.026)*size];''').replace('const numeric=smooth(k,275,300);','const numeric=fade;').replace('const show=1-numeric;','const show=0;').replace("'#F0D9FF',branch)","'#F0D9FF',branch*fade)").replace('const fieldAlpha=smooth(k,41,77);','const fieldAlpha=fade;').replace('const result=smooth(k,564,608);','const result=fade;')
(d/'composite.js').write_text((d/'state.js').read_text('utf-8-sig')+'\n'+s,'utf8')
for key in ['initial','prefix','factor','rest','delta']:(d/(key+'.png')).write_bytes((src/(key+'.png')).read_bytes())
s=(src/'render.cjs').read_text('utf8').replace("scout?'scout':'orbit'","scout?'scout':'frames'").replace('[0,85,176,275,387,441,497,563,660]','[0,48,105,182,230,260,312,381]').replace('length:699','length:382')
(d/'render.cjs').write_text(s,'utf8')
s=Path('tmp/intuition-table/install.jsx').read_text('utf-8-sig').replace('begin=44463,end=44715','begin=46712,end=47094').replace('第四节_门内外路径并排判读.mp4','第四节_AB效应_右绕与随行相位_去说明文字.mp4').replace('第四节_殴打直觉_旋转落桌.mp4','第四节_同桌对照_门扫过方块.mp4').replace('44463–44715，旋转盖到香蕉位置','46712–47094，同桌双门扫过方块')
(d/'install.jsx').write_text(s,'utf8')
(d/'inspect.jsx').write_text(Path('tmp/desk-solenoid/inspect.jsx').read_text('utf8').replace('46713','47095').replace('45508','46711'),'utf8')
s=(src/'proof.jsx').read_text('utf-8-sig');a=s.index('var frames=');b=s.index(';',a)
(d/'proof.jsx').write_text((s[:a]+'var frames=[46711,46712,46760,46817,46942,46972,47093]'+s[b:]).replace('tmp/desk-ab-packets','tmp/desk-analogy'),'utf8')
