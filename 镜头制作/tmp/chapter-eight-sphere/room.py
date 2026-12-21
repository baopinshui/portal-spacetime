import re
def interior(s,d,sub):
    r=(d.parents[1]/'Weyl-3+1D.html').read_text('utf8')
    base=r[r.index('float stripe(float x'):r.index('// The boosted past null tangent')].strip()
    base=base.replace('float t=roomTime+ct*invC;', 'float t=roomTime;').replace(',float ct)',')').replace(',ct);',');').replace(',h.ct);',');').replace('// ct is the signed time of the actual ray event relative to the camera.','')
    code=(d/'room.glsl').read_text('utf8').replace('MATERIALS',base)
    atlas=r[r.index('function makeAtlas(gl)'):r.index('const vert=',r.index('function makeAtlas(gl)'))]
    place=re.search(r'const setDesk=(.*?);',r).group(1)
    mesh=(d/'room.js').read_text('utf8').replace('ROOM_PLACEMENT',place)
    s=sub(s,'  slab(0,2,-9,100,98,.16,0,walnut,M.wood,.03);\n  slab(0,17.5,-8.8,78,.3,27,0,[.18,.18,.172],M.wall,.04);',mesh)
    s=sub(s,'uniform mat3 octant;',code+'\nuniform mat3 octant;')
    s=sub(s,'    if(material==19)', '''    if(material>=20){
      vec3 v=normalize(world-eye);
      color=vec4(finishRoom(material,N,v),1.);return;
    }
    if(material==19)''')
    s=sub(s,'  const names=\'octant progress',atlas+'  const names=\'letters roomTime octant progress')
    s=sub(s,'  const printed=gl.createTexture();', '''  gl.activeTexture(gl.TEXTURE9);makeAtlas(gl);gl.uniform1i(U.letters,9);gl.activeTexture(gl.TEXTURE0);
  const printed=gl.createTexture();''')
    s=sub(s,'      gl.uniform1f(U.slide,shape.slide);','      gl.uniform1f(U.roomTime,47.91+shape.k/60);\n      gl.uniform1f(U.slide,shape.slide);')
    return s