from pathlib import Path
import json
import re
import shutil
import matplotlib
matplotlib.use('Agg')
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
from PIL import Image, ImageFilter
import io

here = Path(__file__).resolve().parent
previous = here.parent / 'chapter-five-embedding-alternative'
cuts = [71188, 71453, 71809, 72113, 72404]
names = ['第五节_两端瞬时共动系', '第五节_共转度规与零角速度对照', '第五节_两门坐标对齐_贴合', '第五节_连接两端坐标系_贴合']
samples = [0, 50, 112, 236, 264, 300, 355, 480, 620, 720, 888, 924, 1020, 1215]

matplotlib.rcParams['mathtext.fontset'] = 'cm'
expressions = {
    'lapse': r'\mathrm{d}s^2=-c^2\!\left(1+\frac{\mathbf{a}(\tau)\,\cdot\,\mathbf{r}}{c^2}\right)^{\!2}\mathrm{d}\tau^2',
    'spatial': r'+\,\mathrm{d}x^2+\mathrm{d}y^2+\mathrm{d}z^2',
    'mixed': r'+\,2(\boldsymbol{\omega}\times\mathbf{r})\cdot\mathrm{d}\mathbf{r}\,\mathrm{d}\tau',
    'time': r'+\,|\boldsymbol{\omega}\times\mathbf{r}|^2\,\mathrm{d}\tau^2',
    'zero': r'\boldsymbol{\omega}=0',
    'metric': r'g_{\mu\nu}=\cdots',
}
for name, expression in expressions.items():
    data = io.BytesIO()
    with matplotlib.rc_context({'savefig.transparent': True}):
        math_to_image('$'+expression+'$', data, prop=FontProperties(size=38), dpi=180, format='png', color='white')
    mask = Image.open(data).convert('RGBA').getchannel('A')
    mask = mask.crop(mask.getbbox())
    padded = Image.new('L', (mask.width+18, mask.height+18))
    padded.paste(mask,(9,9))
    stroke = Image.new('RGBA', padded.size,(18,27,29,0))
    stroke.putalpha(padded.filter(ImageFilter.MaxFilter(9)))
    glyph = Image.new('RGBA', padded.size,'white')
    glyph.putalpha(padded)
    stroke.alpha_composite(glyph)
    stroke.save(here/(name+'.png'))

scene = (previous/'scene.html').read_text('utf8').split('</script><script>const output=document.createElement')[0]
scene = scene.replace('for(let i=0;i<2;i++)rimShadow(world(centers[i]),axes[i]);', '''if(window.chartGrid)window.chartGrid(ctx,p=>project(world(p)));
    for(let i=0;i<2;i++){
      ctx.save();ctx.globalAlpha=window.chartOpacity[i];
      if(ctx.globalAlpha>0)rimShadow(world(centers[i]),axes[i]);
      ctx.restore();
    }''')
scene = scene.replace('gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,remote(i,centers,yaw,alpha));',
'''const opacity=window.chartOpacity[i];
      if(opacity<=0)continue;
      gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
      const delta=sub(eye,centers[i]), distanceToPlane=Math.abs(delta[0]*Math.sin(yaw[i])-delta[1]*Math.cos(yaw[i]));
      const cx=project(world(centers[i]))[0];
      if(window.chartCrop && (cx<window.chartCrop[0]-370 || cx>window.chartCrop[1]+370))continue;
      if(distanceToPlane>.0003){
        gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,remote(i,centers,yaw,alpha));
      }''')
scene=scene.replace('draw(plane,0,0,1);draw(lip,1,0,1);','if(distanceToPlane>.0003)draw(plane,0,0,opacity);draw(lip,1,0,opacity);')
scene=scene.replace('window.exitCut=null;ctx.drawImage(surfaceCanvas,0,0);',
                    'window.exitCut=null;ctx.drawImage(surfaceCanvas,0,0);window.chartDoorLayer=surfaceCanvas;')
motion=(previous/'shot.js').read_text('utf-8-sig')
shared=motion[motion.index('const rad='):motion.index('const old=new Image')]
camera=motion[motion.index('function ease'):motion.index('function desk(cam')]
(here/'scene.html').write_text(scene+'</script><script>'+shared+camera+(here/'shot.js').read_text('utf8')+'</script></body></html>', 'utf8')
total=cuts[-1]-cuts[0]
render=(previous/'render.cjs').read_text('utf8').replace('length:1333',f'length:{total}')
(here/'render.cjs').write_text(render,'utf8')
enc=(previous/'encode.py').read_text('utf8').replace('range(1333)', f'range({total})')
edits=list(zip(cuts,cuts[1:],names))
enc=re.sub(r'^clips = .*$', 'clips = '+repr([(a-cuts[0],b-a,n) for a,b,n in edits]),enc,flags=re.M)
enc=enc.replace("(clips[:2] if '--opening' in sys.argv else clips[2:])","(clips[2:] if '--join-only' in sys.argv else clips)")
(here/'encode.py').write_text(enc,'utf8')
install=(previous/'install.jsx').read_text('utf8').replace(previous.name,here.name)
for a,b in [('第五节_双门平视与四圈解缠绕','第五节_抛开嵌入与双门持续运动'),('a===69048&&b===69855','a===70780&&b===71188'),('a<71188&&b>69855','a<72404&&b>71188'),('pos/T>=69855&&pos/T<71188?pos:String(69855*T)','pos/T>=71188&&pos/T<72404?pos:String(71188*T)')]:
    assert a in install
    install=install.replace(a,b)
install=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps([[a,b,n+'.mp4'] for a,b,n in edits],ensure_ascii=False)+';',install)
(here/'install.jsx').write_text(install,'utf8')
proof=(previous/'proof.jsx').read_text('utf8').replace(previous.name,here.name).replace('69855+','71188+')
(here/'proof.jsx').write_text(re.sub(r'frames=\[.*?\]','frames='+str([-1]+samples),proof),'utf8')
verify=(previous/'verify.py').read_text('utf8')
verify=re.sub(r'^cuts=.+$', 'cuts='+repr(cuts),verify,flags=re.M)
verify=re.sub(r'for k in \[.*?\]:','for k in '+repr([-1]+samples)+':',verify)
(here/'verify.py').write_text(verify.replace('chapter-five-dirac-gates/delivery/f1032.jpg',previous.name+'/delivery/f1332.jpg'),'utf8')
shutil.copyfile(here.parent/'chapter-five-winding-motion/run-jsx.ps1',here/'run-jsx.ps1')
