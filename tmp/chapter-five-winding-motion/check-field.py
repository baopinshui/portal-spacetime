from pathlib import Path
w=Path(__file__).resolve().parent
runner=(w/'render.cjs').read_text('utf8')
start=runner.index('const option=')
end=runner.index('ws.close()',start)
runner=runner[:start]+'''
console.log(await ev(`(()=>{const w=document.querySelector('#field').contentWindow;return [750,995,1070,1200,1380,1561].map(k=>{
 const cv=w.fieldFrame(k,3),gl=cv.getContext('webgl2'),a=new Uint8Array(cv.width*cv.height*4);
 gl.readPixels(0,0,cv.width,cv.height,gl.RGBA,gl.UNSIGNED_BYTE,a);
 const hist={};for(let i=0;i<a.length;i+=4){const key=String(a[i]);hist[key]=(hist[key]||0)+1;}
 return [k,hist];})})()`));
'''+runner[end:]
(w/'probe.cjs').write_text(runner,'utf8')
