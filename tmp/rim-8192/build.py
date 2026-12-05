from pathlib import Path
d=Path('tmp/rim-8192');src=Path('tmp/thin-deep-flip')
def read(n):return (src/n).read_text('utf-8-sig')
s=read('orbit.js').replace('  resize();','  resize();\n  settings.budget=8192;',1)
needle='    ctx.drawImage(canvas,0,0,960,1080,0,0,960,1080);'
s=s.replace(needle,'''    if(window.auditBudget){
      const tests=[],codes=[];
      const buf=new Uint8Array(960*1080*4);
      for(const budget of [512,8192]){
        settings.debug=5;settings.budget=budget;
        draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
        gl.readPixels(0,0,960,1080,gl.RGBA,gl.UNSIGNED_BYTE,buf);
        const hist={},cols=new Uint32Array(960),status=new Uint8Array(960*1080);
        for(let j=0;j<status.length;j++){const t=status[j]=buf[4*j];hist[t]=(hist[t]||0)+1;if(t===2)cols[j%960]++;}
        tests.push({budget,hist,cols:Array.from(cols).map((v,i)=>[i,v]).filter(x=>x[1])});codes.push(status);
      }
      let resolved=0,remaining=0,other=0;
      for(let j=0;j<codes[0].length;j++)if(codes[0][j]===2){if(codes[1][j]===0)resolved++;else if(codes[1][j]===2)remaining++;else other++;}
      window.rayCheck={n,state:actual.state,E:actual.E,tests,resolved,remaining,other};
      settings.debug=0;settings.budget=8192;draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
    }
'''+needle)
(d/'orbit.js').write_text(s,'utf8')
s=read('render.cjs')
s=s.replace("fs.readFileSync('portal_realtime_v3_3.html','utf8')","fs.readFileSync(path.join(dir,'../thin-deep-flip/delivery/scene.html'),'utf8')")
i=s.index('fs.writeFileSync(file,html.replace');j=s.index('const chrome=',i)
s=s[:i]+'''const lo=html.indexOf('window.startOrbit = function (previous)'),hi=html.indexOf('syncParameters();syncCameraUI();initialize();',lo);
if(lo<0||hi<0||!html.includes('clamp(settings.budget|0,1,4096)'))throw Error('render hook not found');
fs.writeFileSync(file,(html.slice(0,lo)+hook+html.slice(hi)).replace('clamp(settings.budget|0,1,4096)','clamp(settings.budget|0,1,8192)'));
'''+s[j:]
for f in ['desk.html','desk.js']:
 s=s.replace("path.join(dir,'"+f+"')","path.join(dir,'../thin-deep-flip/"+f+"')")
i=s.index('const check=');j=s.index('const notes=',i)
s=s[:i]+'''const check=process.argv.includes('--check'),frames=check?[381]:Array.from({length:info.frames},(_,i)=>i);
await ev('window.auditBudget='+check);
'''+s[j:]
s=s.replace("if(check||i%60===0)notes.push(await ev('frameDiagnostics'));","if(check||i%60===0)notes.push(await ev(check?'rayCheck':'frameDiagnostics'));")
(d/'render.cjs').write_text(s,'utf8')
