from pathlib import Path
import re
W=Path(__file__).resolve().parent
sources={'steady-plane-passage':('final3',285,876),'rim-orbit-sequence':('final3',0,303),'neck-light-lap':('final3',304,1627),'outer-rim-ba':('final3',0,571),'orbit-back-follow':('final',0,758),'rim-8192':('delivery',0,541),'cone-readability':('delivery',0,27)}
def write(p,s):p.write_text(s,encoding='utf8')
def read(p):return p.read_text(encoding='utf-8-sig')
for name,(sub,start,end) in sources.items():
 d=W.parent/name
 target=W/name
 target.mkdir(exist_ok=True)
 (target/'ink-final').mkdir(exist_ok=True)
 src=W.parent/'thin-deep-flip' if name=='rim-8192' else d
 s=read(src/'desk.html')
 cut=s.index('const fragment=`#version 300 es')
 pos=s.index('void main(){',cut)
 s=s[:pos]+read(W/'paper-ink.glsl')+'\n'+s[pos:]
 key='if(kind==6 && uv.x< -100.){'
 assert key in s,name
 s=s.replace(key,key+'if(useSurfaceInk>.5)discard;')
 key='color=vec4(paper,mix(surfaceAlpha,1.,letterCoverage));'
 assert key in s
 s=s.replace(key,'''if(inkPass>.5 && (kind==2 || (kind==1 && abs(leaf)>.99)) && inkFrame.z>0.){
 vec4 stamp=receiverInk(unscaledPaper.xy*inkShape.w,uv.y,kind==2,sign(leaf));
 color=vec4(stamp.rgb*clamp(shade,.68,1.08),stamp.a);return;
 }if(inkPass>.5)discard;'''+key)
 s=s.replace("const names='","const names='inkPass useSurfaceInk inkPose inkRadial inkFrame inkShape ")
 key='gl.uniform1i(U.downward,'
 s=s.replace(key,'''gl.uniform1f(U.inkPass,0);gl.uniform1f(U.useSurfaceInk,window.inkMode||0);if(window.receiverStamp){const m=window.receiverStamp;gl.uniform4fv(U.inkPose,m.pose);gl.uniform4fv(U.inkRadial,m.radial);gl.uniform4f(U.inkFrame,m.ft,m.fm,m.on*(window.markOpacity??1),0);gl.uniform4fv(U.inkShape,m.shape);}'''+key)
 key="if(window.variantMode===3)drawRays();"
 assert key in s, name
 s=s.replace(key,"""if(window.variantMode===3){
 drawRays();
 if(window.inkMode){gl.colorMask(false,false,false,false);gl.depthMask(true);gl.clear(gl.DEPTH_BUFFER_BIT);gl.bindVertexArray(environment.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,desk.count);drawPaper();gl.colorMask(true,true,true,true);gl.depthMask(false);gl.uniform1f(U.inkPass,1);gl.depthFunc(gl.LEQUAL);gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(-1,-4);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);drawPaper();gl.disable(gl.BLEND);gl.disable(gl.POLYGON_OFFSET_FILL);gl.depthMask(true);gl.depthFunc(gl.LESS);gl.uniform1f(U.inkPass,0);}
 }""")
 write(target/'desk.html',s)
 s=read(src/'desk.js')
 key='const triangle='
 assert key in s
 scale='.6' if 'receiver[0]/.6' in s else 'a'
 s=s.replace(key,'''const [px,py,pz,nx,ny,nz]=receiver;
 const nxy=Math.hypot(nx,ny), dx=px-Math.max(-R,Math.min(R,px)), dist=Math.hypot(dx,py);
 const rx=nxy>1e-6?-nx/nxy:dist>1e-9?dx/dist:0,ry=nxy>1e-6?-ny/nxy:dist>1e-9?py/dist:1;
 const alpha=Math.atan2(nz,nxy),ft=-ry*f[0]+rx*f[1],fm=(rx*f[0]+ry*f[1])*Math.sin(alpha)+f[2]*Math.cos(alpha);
 const fl=Math.hypot(ft,fm);
 window.receiverStamp={pose:[px,py,h*alpha+(nxy<1e-6?Math.sign(nz)*(dist-a):0),0],radial:[rx,ry,0,Math.sign(nz)],ft:fl?ft/fl:0,fm:fl?fm/fl:1,on:data.showMarker===false?0:1,shape:[R,a,h,SCALE]};
 '''.replace('SCALE',scale)+key)
 write(target/'desk.js',s)
 s=read(d/sub/'scene.html')
 ix=s.index('window.orbitFrame=' if 'window.orbitFrame=' in s else 'window.diameterFrame=')
 s=s[:ix]+s[ix:].replace('draw({rect:', 'void({rect:')
 s=re.sub(r"return (?:out|output)\.toDataURL\('image/jpeg',[.\d]+\)\.split\(','\)\[1\];",'return 0;',s)
 write(target/'scene.html',s)
 raw=read(d/'render.cjs')
 a=raw.index('const chrome=spawn(');b=raw.index('const check=',a);init=raw[a:b]
 init=re.sub(r"path.join\(dir,'(?:\.\./thin-deep-flip/)?(desk\.(?:js|html))'\)",r"path.join(out,'\1')",init)
 runner=raw[:raw.index('(async()=>{')]+'''(async()=>{const out=__dirname,mode=3,file=path.join(out,'scene.html'),prof=fs.mkdtempSync(path.join(os.tmpdir(),'paper-ink-'));
 '''+init+'''
 await ev("rayDesk.contentWindow.eval("+JSON.stringify("(function(){"+fs.readFileSync(path.join(out,'../patch-capture.js'),'utf8')+"})()")+");true");
 await ev("window.panelOffset=960;const drawPanel=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(...args){if(args[0]===rayDesk.contentWindow.lastPanel)window.panelOffset=args[1];return drawPanel.apply(this,args)};true");
 const frames=process.argv.length>2?process.argv.slice(2).map(Number):Array.from({length:END-START+1},(_,i)=>START+i);
 for(const n of frames){let stem=path.join(out,'ink-final',String(n).padStart(4,'0'));
 if(fs.existsSync(stem+'.json'))continue;
 let result=await ev('rayDesk.contentWindow.diff=null;(window.diameterFrame||window.orbitFrame)('+n+');({offset:panelOffset,diff:rayDesk.contentWindow.diff,stamp:rayDesk.contentWindow.receiverStamp})');
 if(result.diff){fs.writeFileSync(stem+'.png',Buffer.from(result.diff.png,'base64'));delete result.diff.png;}
 fs.writeFileSync(stem+'.json',JSON.stringify(result));if(n%100===0||frames.length<10)console.log(n,JSON.stringify(result));}
 ws.close();
 }finally{chrome.kill();}
 })().catch(e=>{console.error(e);process.exit(1)});
 '''.replace('START',str(start)).replace('END',str(end))
 write(target/'run.cjs',runner)
