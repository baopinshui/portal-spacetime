from pathlib import Path
d=Path('tmp/paper-grid/legacy');d.mkdir(exist_ok=True)
p=Path('portal_embedding_studio.html');s=p.read_text(encoding='utf8')
a=s.index('<script data-source="embedding/paper-render.js">');z=s.index('</script>',a)
script=s[a:z]
a0=script.index('void main(){',script.index('const fragment='));z0=script.index('}`;',a0)+1
script=script[:a0]+'''uniform bool legacy;
void main(){
 if(kind==1){
   if((legacy || build.x<1.) && build.x>0. && abs(leaf)>.99 && stadium(world.xy,stock.x*build.x)<build.x)discard;
   color=vec4(1,0,0,1);return;
 }
 if(kind==2){
   float band=max(.0038,build.z);
   if(((legacy || band<1.) && uv.x>band) || ((legacy || build.y<1.) && uv.y>build.y) || build.y<=0.)discard;
   vec2 grid=uv*vec2(64.,7.),width=max(fwidth(grid),vec2(.00001)),dist=abs(fract(grid+.5)-.5);
   vec2 lines=1.-smoothstep(vec2(.026)-width*.48,vec2(.032)+width*.55,dist);
   float edge=1.-smoothstep(0.,max(fwidth(uv.x)*1.4,.0034),band-uv.x);
   float other=max(.78*edge,1.-smoothstep(.002,.009,band));
   float oldGuide=max(.58*lines.x,other),both=max(.58*max(lines.x,lines.y),other);
   color=vec4(1,legacy?0.:(both-oldGuide)*build.w*.8,0,1);return;
 }
 discard;
}'''+script[z0:]
script=script.replace("const names='kind","const names='legacy kind").replace('gl.uniform1f(U.fold,s.fold);','gl.uniform1i(U.legacy,window.legacy?1:0);gl.uniform1f(U.fold,s.fold);').replace('s.cut===1?ranges.cutSheet','s.cut===1&&!window.legacy?ranges.cutSheet')
a0=script.index('    gl.bindFramebuffer(gl.FRAMEBUFFER,depth.framebuffer);');z0=script.index('    return canvas;',a0)
script=script[:a0]+'''    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.clearColor(0,0,0,1);gl.uniform1i(U.shadowPass,0);gl.viewport(0,0,width,height);
    gl.enable(gl.DEPTH_TEST);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);drawPaper();
'''+script[z0:]
s=s[:a]+script+s[z:];(d/'desk.html').write_text(s,encoding='utf8')
r=Path('tmp/static-observers/render.cjs').read_text(encoding='utf8');a=r.index("await ev(fs.readFileSync(path.join(dir,'scene.js')");z=r.index('ws.close()',a)
r=r[:a]+'''await ev(fs.readFileSync(path.join(dir,'mask.js'),'utf8'));
const frames=process.argv.includes('--check')?[950,1230,1590,1925]:Array.from({length:3240-721},(_,i)=>i+721);
for(const n of frames){const buf=await ev('maskAt('+n+')');fs.writeFileSync(path.join(dir,'m'+n+'.png'),Buffer.from(buf,'base64'));if(n%400===0)console.log(n);}
'''+r[z:];(d/'render.cjs').write_text(r,encoding='utf8')
