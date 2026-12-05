from pathlib import Path
import re,base64,io,json
import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib import patheffects
from PIL import Image
w=Path(__file__).resolve().parent; root=w.parents[1]
mpl.rcParams['mathtext.fontset']='cm'
def formula(expr,pt):
 fig=Figure(figsize=(18,2.4),dpi=120,facecolor='none');FigureCanvasAgg(fig)
 fig.text(.035,.32,'$'+expr+'$',fontsize=pt,color='#fffaf0',path_effects=[patheffects.withStroke(linewidth=2.5,foreground='#233532')])
 fig.canvas.draw();im=Image.frombytes('RGBA',fig.canvas.get_width_height(),fig.canvas.buffer_rgba().tobytes());im=im.crop(im.getbbox());buf=io.BytesIO();im.save(buf,format='PNG')
 return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
D=r'\mathrm{d}'
assets={'flat':formula(r'\mathrm{d}s^2=-c^2\,\mathrm{d}t^2+\mathrm{d}x^2+\mathrm{d}y^2+\mathrm{d}z^2',34),
'acc':formula(r"\mathrm{d}s^2=-\left(1+\frac{\alpha x'}{c^2}\right)^2c^2\,\mathrm{d}\tau^2+\mathrm{d}x'^2+\mathrm{d}y'^2+\mathrm{d}z'^2",34)}
(w/'math.json').write_text(json.dumps(assets),'utf8')
html=(root/'剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
def patch(old,new):
 global html
 assert html.count(old)==1,old
 html=html.replace(old,new)
patch('  return {data:new Float32Array(data),count:data.length/12,deskCount', '''  function blocks(poses){
    data.length=0;
    for(const [i,p] of poses.entries()){
      const [x,y,contract]=p, W=1.09*contract,D=1.09,H=1.09,angle=-.08;
      const col=i?[.94,.55,.18]:[.13,.57,.80];
      slab(x,y,.026,W,D,H,angle,col,M.matte,.085);
      const ca=Math.cos(angle),sa=Math.sin(angle);
      for(const u of [-.28,-.18]){
        slab(x+u*ca,y+u*sa,.026+H-.001,.036,D*.71,.005,angle,
             i?[1,.84,.52]:[.61,.89,.96],M.matte,.010);
      }
    }
    return new Float32Array(data);
  }
  return {blocks,data:new Float32Array(data),count:data.length/12,deskCount''')
patch('const aspect=width/height;\n    \n    const progress=', '''const blocks=desk.blocks(window.blockState||[]), count=blocks.length/12;
    if(!window.blockGPU)window.blockGPU=geometryBuffer(gl,true);
    gl.bindBuffer(gl.ARRAY_BUFFER,window.blockGPU.buffer);gl.bufferData(gl.ARRAY_BUFFER,blocks,gl.DYNAMIC_DRAW);
    function drawBlocks(){gl.bindVertexArray(window.blockGPU.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,count);}
    const aspect=width/height;
    const progress=''')
patch('const shadowKey=[isolated','const shadowKey=[JSON.stringify(window.blockState),isolated')
patch('gl.drawArrays(gl.TRIANGLES,...desk.casters);','gl.drawArrays(gl.TRIANGLES,...desk.casters);drawBlocks();')
patch('gl.drawArrays(gl.TRIANGLES,0,desk.count);','gl.drawArrays(gl.TRIANGLES,0,desk.count);drawBlocks();')
(w/'desk.html').write_text(html,'utf8')
driver=(root/'tmp/desk-analogy/render.cjs').read_text('utf8')
a=driver.index('const encoded={};');b=driver.index('ws.close();',a)
driver=driver[:a]+'''await ev(fs.readFileSync(path.join(dir,'shot.js'),'utf8')+';setupDesk('+fs.readFileSync(path.join(dir,'math.json'),'utf8')+')');
const scout=process.argv.includes('--scout'),out=path.join(dir,scout?'scout':'delivery');fs.mkdirSync(out,{recursive:true});
const frames=scout?[0,23,44,72,114,158,192,246,278,319,386,438,480,550,633]:Array.from({length:634},(_,i)=>i);
for(const k of frames){const f=path.join(out,'f'+String(k).padStart(4,'0')+'.jpg');if(!scout&&fs.existsSync(f))continue;
const bg=k<43?fs.readFileSync(path.join(dir,'outgoing','f'+(1024+k)+'.jpg')).toString('base64'):null;
fs.writeFileSync(f,Buffer.from(await ev('deskFrame('+k+','+JSON.stringify(bg)+')'),'base64'));if(k%120===0)console.log(k);}
'''+driver[b:]
(w/'render.cjs').write_text(driver,'utf8')
names=['第六节_双惯性系互换与脱离跟随','第六节_静止系与加速系的度规']
enc=(root/'tmp/chapter-six-b-reveal/encode.py').read_text('utf8')
(w/'encode.py').write_text(re.sub(r'^cuts=.*$',f'cuts={[(0,278,names[0]),(278,634,names[1])]!r}',enc,flags=re.M),'utf8')
s=(root/'tmp/chapter-six-b-reveal/append.jsx').read_text('utf-8-sig').replace('chapter-six-b-reveal','chapter-six-desk-frames').replace('第六节_A门红移与穿门至B','第六节_B门频移_原速').replace('a===79280&&b===79467','a===79673&&b===79898').replace('a<79898&&b>79467','a<80532&&b>79898')
s=s.replace('if(!joined||!backup.exists)','if(!joined||backup.exists)').replace('var assets=[],placed=[];','save();if(!project.copy(backup.fsName))throw Error("备份失败");var assets=[],placed=[];')
(w/'install.jsx').write_text(re.sub('var edits=.*?;', 'var edits='+json.dumps([[79898,80176,names[0]+'.mp4'],[80176,80532,names[1]+'.mp4']],ensure_ascii=False)+';',s),'utf-8-sig')
