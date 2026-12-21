from pathlib import Path
work=Path.cwd()
prev=work.parent/'desk-keep-context'
for f in ['live.ps1','install.jsx','inspect.jsx']:
 (work/f).write_text((prev/f).read_text('utf-8-sig').replace('desk-keep-context',work.name).replace('10800','11957').replace('12650','13102'),'utf8')
for group,first,end,keys in [('band',294,602,[320,352,371,392,412,438,479,601]),('metric',0,109,[0,35,64,82,96,108])]:
 d=work/group; d.mkdir(exist_ok=True)
 src=prev/'band' if group=='band' else work.parent/'mat-sign/induced-metric'
 html=(src/'desk.html').read_text('utf-8-sig')
 html=html.replace('uniform bool focusOnly;','uniform bool focusOnly,stripContext;').replace("gridStrength observer'.split","gridStrength observer stripContext'.split")
 html=html.replace('gl.uniform4fv(U.observer,','gl.uniform1i(U.stripContext,s.stripOnly?1:0);gl.uniform4fv(U.observer,')
 a=html.index('void main(){',html.index('uniform bool focusOnly,stripContext;'))
 b=html.index('}'+chr(96)+';',a)
 html=html[:a]+'''void materialColor(){'''+html[a+len('void main(){'):b]+'''
}
void main(){
  if(stripContext && (kind==1||kind==2) && unscaledPaper.x>-.025 && unscaledPaper.x<1.025){
    float y=unscaledPaper.y;
    if((kind==2 && y<0.) || (kind==1 && y<-.99999 && y> -2.30))discard;
  }
  materialColor();
  if(stripContext && kind!=4 && !shadowPass)color.rgb=.30*color.rgb;
'''+html[b:]
 html=html.replace('const shadowKey=[isolated,','const shadowKey=[!!s.stripOnly,isolated,')
 a=html.index('    if(s.stripOnly){')
 b=html.index('    gl.bindVertexArray(environment.vao);',a)
 html=html[:a]+html[b:]
 html=html.replace('    drawPaper();\n    if(s.ink>0){','''    drawPaper();
    if(s.stripOnly){
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.bindVertexArray(paper.vao);gl.uniform1i(U.kind,4);gl.drawArrays(gl.TRIANGLES,...ranges.observerStrip);return canvas;
    }
    if(s.ink>0){''')
 assert html.count('...ranges.observerStrip)')==1
 (d/'desk.html').write_text(html,'utf8')
 js=(src/'scene.js').read_text('utf-8-sig')
 (d/'scene.js').write_text(js,'utf8')
 driver=(src/'render.cjs').read_text('utf-8-sig')
 a=driver.index('const frames=')
 driver=driver[:a]+f'const frames=check?{keys}:Array.from({{length:{end-first}}},(_,n)=>n+{first});\n'+driver[driver.index('for(const n of frames)'):]
 if group=='metric':driver=driver.replace("await ev('loadLabels('+fs.readFileSync(path.join(dir,'labels.json'),'utf8')+')');",'')
 (d/'render.cjs').write_text(driver,'utf8')
