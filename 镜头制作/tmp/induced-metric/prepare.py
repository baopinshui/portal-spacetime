from pathlib import Path
import json,base64,io
from matplotlib import mathtext,rcParams
from matplotlib.font_manager import FontProperties
from PIL import Image
d=Path('tmp/induced-metric'); b=Path('tmp/seam-audit/band')
h=(b/'desk.html').read_text(encoding='utf-8')
a=h.index('  if(focusOnly && !shadowPass)');z=h.index('  if(shadowPass)',a)
h=h[:a]+'''  float run=uv.x*(4.*stock.x+6.2831853);
  if(run>2.*stock.x+3.14159265)run-=4.*stock.x+6.2831853;
  float chartU=stock.x+run;
  if(focusOnly && !shadowPass && kind!=0){
    if(kind!=2 || chartU< -1.52 || chartU>3.04)discard;
  }
'''+h[z:]
h=h.replace('color=vec4(1.,.945,.814,1.);return;', 'color=focusOnly?vec4(.35,.34,.29,1.):vec4(1.,.945,.814,1.);return;')
h=h.replace('color=vec4(pow(vec3(1.)-exp(-linear*1.08),vec3(1./2.2)),1.);return;', '''vec3 deskColor=pow(vec3(1.)-exp(-linear*1.08),vec3(1./2.2));
    color=vec4(focusOnly?mix(vec3(.055,.072,.075),deskColor,.29):deskColor,1.);return;''')
a=h.index('  if(kind==2 && gridStrength>0.)');z=h.index('  if(kind==2 && observer.y',a)
h=h[:a]+'''  if(kind==2 && gridStrength>0.){
    vec2 coord=vec2(chartU/(chartU<0.?.24:.38),8.*uv.y);
    vec2 dist=abs(fract(coord+.5)-.5)/max(fwidth(coord),vec2(.00001));
    float grid=1.-smoothstep(.25,1.35,min(dist.x,dist.y));
    paper=mix(paper,vec3(.36,.395,.41),grid*gridStrength*.58);
    float width=chartU<0.?1.52:3.04;
    float edgeU=min(abs(chartU),abs(width-abs(chartU)))/max(fwidth(chartU),.00001);
    float edgeV=min(uv.y,1.-uv.y)/max(fwidth(uv.y),.00001);
    vec3 contour=chartU<0.?vec3(.93,.225,.23):vec3(.58,.85,.16);
    float edge=1.-smoothstep(3.1,4.4,min(edgeU,edgeV));
    paper=mix(paper,contour,gridStrength*edge);
  }
'''+h[z:];(d/'desk.html').write_text(h,encoding='utf8')
r=(b/'render.cjs').read_text(encoding='utf8').replace("'--headless=new'","'--disable-accelerated-2d-canvas','--headless=new'")
r=r.replace("await ev(fs.readFileSync(path.join(dir,'scene.js'),'utf8'));","await ev(fs.readFileSync(path.join(dir,'scene.js'),'utf8'));await ev('loadLabels('+fs.readFileSync(path.join(dir,'labels.json'),'utf8')+')');")
r=r.replace('Array.from({length:522},(_,i)=>i+(80))',"check?[0,40,95,160,228,300,350,425,542]:Array.from({length:543},(_,i)=>i)")
(d/'render.cjs').write_text(r,encoding='utf8')
s=(b/'scene.js').read_text(encoding='utf8');(d/'camera.js').write_text(s[:s.index(' window.drawNext=k=>')],encoding='utf8')
rcParams['mathtext.fontset']='stix'
expr={'general':(r'g_{ij}=\partial_i\mathbf{X}\!\cdot\!\partial_j\mathbf{X}',51,'#ffffff'),
'cyl':(r'\mathrm{d}\ell^2=\mathrm{d}x^2+h^2\,\mathrm{d}\theta^2',34,'#f5f8ee'),
'cap1':(r'\mathrm{d}\ell^2=h^2\,\mathrm{d}\theta^2',34,'#fff5f1'),
'cap2':(r'+\,(a-h\cos\theta)^2\,\mathrm{d}\beta^2',34,'#fff5f1')}
expr.update({k:(v,37,{'theta':'#b9f5ff','beta':'#f4d4ff'}.get(k,'#fff2ad')) for k,v in [('a','a'),('h','h'),('x','x'),('theta',r'\theta'),('beta',r'\beta')]})
labels={}
for k,(f,size,col) in expr.items():
 # A transparent Agg sprite keeps glyph edges clean over either material.
 from matplotlib.figure import Figure
 from matplotlib.backends.backend_agg import FigureCanvasAgg
 fig=Figure(figsize=(12,1.8),dpi=110,facecolor='none');FigureCanvasAgg(fig);fig.text(.02,.36,'$'+f+'$',size=size,color=col);fig.canvas.draw()
 im=Image.frombytes('RGBA',fig.canvas.get_width_height(),fig.canvas.buffer_rgba().tobytes());im=im.crop(im.getbbox())
 if k in ['a','h','x','theta','beta']:
  from PIL import ImageFilter,ImageOps
  im=ImageOps.expand(im,border=4);outline=Image.new('RGBA',im.size,(50,44,34,255));outline.putalpha(im.getchannel('A').filter(ImageFilter.MaxFilter(7)));outline.alpha_composite(im);im=outline
 buf=io.BytesIO();im.save(buf,format='PNG');labels[k]='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
(d/'labels.json').write_text(json.dumps(labels),encoding='utf8')
