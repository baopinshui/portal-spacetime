from pathlib import Path
from PIL import Image,ImageFilter
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
import numpy as np

work=Path(__file__).resolve().parent
root=work.parents[1]
prior=work.parent/'chapter-five-v33-handoff'
timing=(work/'timing.js').read_text('utf8')
field=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
anchor='syncParameters();syncCameraUI();initialize();'
assert field.count(anchor)==1
(work/'field.html').write_text(field.replace(anchor,'(()=>{'+timing+(work/'field.js').read_text('utf8')+'})();\n'+anchor),'utf8')
template=(root/'剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
end=template.index('</script>',template.index('root.PortalPaperRender={frame:'))+9
prev=(work.parent/'chapter-five-embedding-alternative/scene.html').read_text('utf8')
start=prev.index('<script>window.drawDeskDoors=')
rig=prev[start:prev.index('</script>',start)+9]
rig=rig.replace('for(let i=0;i<2;i++)rimShadow','for(let i=0;i<(window.coincident?1:2);i++)rimShadow')
rig=rig.replace('for(let i=0;i<2;i++){\n      gl.bindTexture','for(let i=0;i<(window.coincident?1:2);i++){\n      if(!window.coincident){gl.bindTexture')
rig=rig.replace('remote(i,centers,yaw,alpha));','remote(i,centers,yaw,alpha));}')
rig=rig.replace('draw(plane,0,0,1);draw(lip,1,0,1);','if(!window.coincident)draw(plane,0,0,1);draw(lip,1,0,1);')
(work/'desk.html').write_text(template[:end]+rig+'<script>(()=>{'+timing+(work/'desk.js').read_text('utf8')+'})();</script></body></html>','utf8')
for name,expr,size in [('a','a',67),('depth',r'\pi h',67),('eq',r'2a=\pi h',91)]:
    tex=MathTextParser('agg').parse('$'+expr+'$',dpi=216,prop=FontProperties(size=size,math_fontfamily='stix'))
    mask=Image.fromarray(np.array(tex.image));mask=mask.crop(mask.getbbox());mask=mask.resize((round(mask.width/3),round(mask.height/3)),Image.Resampling.LANCZOS)
    padded=Image.new('L',(mask.width+10,mask.height+10));padded.paste(mask,(5,5))
    shadow=Image.new('RGBA',padded.size,(22,28,30));shadow.putalpha(padded.filter(ImageFilter.MaxFilter(7)))
    ink=Image.new('RGBA',padded.size,'#fffdf6');ink.putalpha(padded);shadow.alpha_composite(ink);shadow.save(work/(name+'.png'))

driver=(prior/'render.cjs').read_text('utf8')
driver=driver.replace("const dir=__dirname,out=path.join(dir,'delivery')","const mode=process.argv[2],dir=__dirname,out=path.join(dir,mode)")
driver=driver.replace("file=path.join(dir,'scene.html')","file=path.join(dir,mode==='desk'?'desk.html':'field.html')")
driver=driver.replace('let state;',"if(mode!=='desk'){let state;")
driver=driver.replace("'beginGateShot('+","'startMatched('+JSON.stringify(mode)+','+")
driver=driver.replace("path.join(dir,'audit.json')","path.join(dir,mode+'-audit.json')")
driver=driver.replace('const option=',""" }else{
for(let j=0;j<150;j++){await delay(100);if(await ev("typeof deskFrame==='function'"))break;}}
const option=""")
driver=driver.replace("Array.from({length:2125},(_,i)=>i)","(mode==='old'?[...range(0,556),...range(2553,2856)]:mode==='sync'?range(524,1764):range(1719,2598))")
driver=driver.replace('const option=',"const range=(a,b)=>Array.from({length:b-a},(_,i)=>a+i);\nconst option=")
driver=driver.replace("'gateShot('+i+')'","(mode==='desk'?'deskFrame':'fieldFrame')+'('+i+')'")
driver=driver.replace("fs.writeFileSync(path.join(dir,'poses.json'),JSON.stringify(await ev('window.gateSampledStates')));",'')
(work/'render.cjs').write_text(driver,'utf8')
