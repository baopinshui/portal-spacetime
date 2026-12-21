from build import d,sub,data
base=d.parent/'chapter-six-axis-flight'/'desk.html'
s=base.read_text('utf8')
s=sub(s,'uniform sampler2D signatureInk;', 'uniform sampler2D signatureInk,metricText;uniform bool hasText;')
s=sub(s,'    color=vec4(focusOnly?mix(vec3(.055,.072,.075),deskColor,.29):deskColor,1.);return;', '''    if(material==13 && n.z>.98 && hasText){
       float inkAmount=texture(metricText,vec2(uv.x,1.-uv.y)).r;
       deskColor=mix(deskColor,vec3(29.,44.,50.)/255.,inkAmount);
    }
    color=vec4(focusOnly?mix(vec3(.055,.072,.075),deskColor,.29):deskColor,1.);return;''')
s=sub(s,'gl.uniform1f(U.inkOpacity,.16);','''gl.uniform1f(U.inkOpacity,.16);
  const printed=gl.createTexture(); let mask=null;
  gl.uniform1i(gl.getUniformLocation(program,'metricText'),8);
  const hasText=gl.getUniformLocation(program,'hasText');''')
s=sub(s,'    const params=f.params,next=', '''    gl.uniform1i(hasText,!!window.metricInk);
    if(window.metricInk && mask!==window.metricInk){
      mask=window.metricInk;
      gl.activeTexture(gl.TEXTURE8);gl.bindTexture(gl.TEXTURE_2D,printed);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,mask);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
      for(const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);
      gl.activeTexture(gl.TEXTURE0);
    }
    const params=f.params,next=''')
s=sub(s,'</body></html>', '<script>\n'+(d/'dark.js').read_text('utf8').replace('INK_DATA',data((d/'metric.png').read_bytes()))+'\n</script></body></html>')
(d/'desk.html').write_text(s,'utf8')
