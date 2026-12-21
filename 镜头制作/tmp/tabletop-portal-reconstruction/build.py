from pathlib import Path
w=Path(__file__).resolve().parent;root=w.parents[1]
src=(root/'剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
def patch(a,b):
 global src
 assert src.count(a)==1,a
 src=src.replace(a,b)
patch('const data=[],contacts=[],scale=', 'let data=[];const contacts=[],scale=')
patch('  slab(0,17.5,-8.8,78,.3,27,0,[.18,.18,.172],M.wall,.04);','')
patch('  return {data:new Float32Array(data),count:data.length/12,deskCount', (w/'mesh.js').read_text('utf-8-sig')+'\n  return {data:new Float32Array(data),count:data.length/12,deskCount')
patch('uniform vec4 lens,stock;', 'uniform vec4 lens,stock;uniform vec2 sensorShift;')
patch('gl_Position=vec4(dot(d,right)*lens.x,dot(d,up)*lens.y,lens.z*z+lens.w,z);','gl_Position=vec4(dot(d,right)*lens.x,dot(d,up)*lens.y,lens.z*z+lens.w,z);gl_Position.xy+=sensorShift*z;')
patch('uniform sampler2D signatureInk;', 'uniform sampler2D signatureInk,portalImgA,portalImgB;uniform int skipMouth,lastPass;')
patch('    vec3 albedo=surface.rgb;','''    vec3 albedo=surface.rgb;
    if(material==21||material==22){
      if(material==skipMouth)discard;
      if(dot(v,n)>0.){
        if(lastPass!=0)discard;
        vec2 st=gl_FragCoord.xy/vec2(textureSize(portalImgA,0));
        color=material==21?texture(portalImgA,st):texture(portalImgB,st);return;
      }
      n=-n;albedo*=.81;material=0;
    }''')
patch("const names='signatureInk","const names='sensorShift portalImgA portalImgB skipMouth lastPass signatureInk")
patch('  const cage=cageGeometry(gl);','''  const apparatus=geometryBuffer(gl,true),portalImages=[];
  let apparatusKey=null,mesh=null,texWidth=0,texHeight=0;
  for(let i=0;i<2;i++){
    const tex=gl.createTexture();portalImages.push(tex);gl.activeTexture(gl.TEXTURE8+i);gl.bindTexture(gl.TEXTURE_2D,tex);
    for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,axis,gl.CLAMP_TO_EDGE);
    for(const filter of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,filter,gl.LINEAR);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    gl.uniform1i(i?U.portalImgB:U.portalImgA,8+i);
  }
  gl.activeTexture(gl.TEXTURE0);
  const cage=cageGeometry(gl);''')
patch('    const aspect=width/height;', '''    if(texWidth!==width||texHeight!==height){
      for(let i=0;i<2;i++){gl.activeTexture(gl.TEXTURE8+i);gl.bindTexture(gl.TEXTURE_2D,portalImages[i]);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,width,height,0,gl.RGBA,gl.UNSIGNED_BYTE,null);}
      gl.activeTexture(gl.TEXTURE0);texWidth=width;texHeight=height;
    }
    const rig=window.tabletopRig;
    if(rig&&apparatusKey!==rig.key){
      mesh=window.apparatusMesh(rig);gl.bindBuffer(gl.ARRAY_BUFFER,apparatus.buffer);gl.bufferData(gl.ARRAY_BUFFER,mesh.all,gl.STREAM_DRAW);apparatusKey=rig.key;
    }
    function drawRig(shadow){if(!mesh||!rig)return;gl.bindVertexArray(apparatus.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,shadow?mesh.solid:mesh.all.length/12);}
    gl.uniform2fv(U.sensorShift,window.sensorShift||[0,0]);gl.uniform1i(U.skipMouth,window.skipMouth||0);gl.uniform1i(U.lastPass,window.lastPass?1:0);
    const aspect=width/height;''')
patch('const shadowKey=[isolated','const shadowKey=[apparatusKey,isolated')
patch('gl.drawArrays(gl.TRIANGLES,...desk.casters);','gl.drawArrays(gl.TRIANGLES,...desk.casters);drawRig(true);')
patch('gl.drawArrays(gl.TRIANGLES,0,desk.count);','gl.drawArrays(gl.TRIANGLES,0,desk.count);drawRig(false);')
patch('    return canvas;\n  };\n}\nlet renderer;', '''    if(window.copyMouth!=null){
      const i=window.copyMouth;gl.activeTexture(gl.TEXTURE8+i);gl.bindTexture(gl.TEXTURE_2D,portalImages[i]);gl.copyTexSubImage2D(gl.TEXTURE_2D,0,0,0,0,0,width,height);gl.activeTexture(gl.TEXTURE0);
    }
    return canvas;
  };
}
let renderer;''')
(w/'desk.html').write_text(src,'utf8')
s=(root/'tmp/chapter-six-desk-frames/render.cjs').read_text('utf8')
a=s.index("await ev(fs.readFileSync(path.join(dir,'shot.js')");b=s.index('ws.close();',a)
s=s[:a]+"""await ev(fs.readFileSync(path.join(dir,'shot.js'),'utf8')+';setup('+fs.readFileSync(path.join(dir,'fit.json'),'utf8')+')');
const scout=process.argv.includes('--scout'),out=path.join(dir,scout?'scout':'frames');fs.mkdirSync(out,{recursive:true});
const frames=scout?[0,16,46,72,106,133,155]:Array.from({length:156},(_,i)=>i);
for(const k of frames){
 const data=await ev('renderDeskShot('+k+','+(scout?960:1920)+')');fs.writeFileSync(path.join(out,String(k).padStart(4,'0')+'.jpg'),Buffer.from(data,'base64'));
 if(k%30===0)console.log(k);
}
console.log(await ev('JSON.stringify(window.depthAudit)'));
"""+s[b:]
(w/'render.cjs').write_text(s,'utf8')
