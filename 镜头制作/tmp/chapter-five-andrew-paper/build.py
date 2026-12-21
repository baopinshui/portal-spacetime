from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
import numpy as np,base64,io
w=Path(__file__).resolve().parent
root=w.parents[1]
src=(root/'剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
src=src[:src.index('</script>',src.index('root.PortalPaperRender={frame:'))+9]
def one(old,new):
    global src
    assert src.count(old)==1,old
    src=src.replace(old,new)
one('  if(sliceMode!=0 && (kind==1||kind==2)){','''  if(kind==1)world.xy=vec2(0.,stock.w+1.57079632679*stock.y)
      +vec2(.90,1.32)*(world.xy-vec2(0.,stock.w+1.57079632679*stock.y));
  if(sliceMode!=0 && (kind==1||kind==2)){''')
one('uniform float ink,fold,paperLift,softPaper,flatten;','uniform float ink,fold,paperLift,softPaper,flatten,bandKey;uniform vec4 mouthInk;uniform sampler2D inkKey;')
one('  color=vec4(paper,1.);',(w/'ink.glsl').read_text('utf8')+'\n  color=vec4(paper,1.);')
one("const names='signatureInk","const names='mouthInk inkKey bandKey signatureInk")
# A small typeset pressure legend printed on the sheet.
legend=Image.new('RGBA',(528,98));draw=ImageDraw.Draw(legend)
def glyph(x,m):
    bitmap=MathTextParser('agg').parse('$'+m+'$',dpi=120,prop=FontProperties(size=33,math_fontfamily='stix')).image
    mask=Image.fromarray(np.asarray(bitmap)); ink=Image.new('RGBA',mask.size,(45,46,54,255));legend.paste(ink,(x,(98-mask.height)//2),mask)
glyph(5,r'p_{\perp}');glyph(123,'-');glyph(473,'+')
for x in range(180,454):
    t=(x-180)/273
    a,b,u=((51,87,173),(238,237,229),2*t) if t<=.5 else ((238,237,229),(219,74,46),2*t-1)
    col=tuple(round(i+(j-i)*u) for i,j in zip(a,b))
    draw.line((x,41,x,56),fill=col+(255,))
from json import dumps
one('  const U=Object.fromEntries(names.map(n=>[n,gl.getUniformLocation(program,n)]));','''  const U=Object.fromEntries(names.map(n=>[n,gl.getUniformLocation(program,n)]));
  gl.activeTexture(gl.TEXTURE6);const it=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,it);
  const legend=Uint8Array.from(atob('''+dumps(base64.b64encode(legend.tobytes()).decode())+'''),c=>c.charCodeAt(0));
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,528,98,0,gl.RGBA,gl.UNSIGNED_BYTE,legend);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.uniform1i(U.inkKey,6);gl.activeTexture(gl.TEXTURE0);''')
one('    const aspect=width/height;','    gl.uniform4fv(U.mouthInk,window.portalInk);gl.uniform1f(U.bandKey,window.bandKey);\n    const aspect=width/height;')
(w/'scene.html').write_text(src+'<script>'+(w/'shot.js').read_text('utf8')+'</script></body></html>','utf8')
r=(root/'tmp/chapter-five-grid-orbit/render.cjs').read_text('utf8')
r=r.replace('limitFrame','paperFrame').replace('length:1702','length:1131').replace('(_,i)=>i','(_,i)=>i+60').replace('(889+i)','i')
(w/'render.cjs').write_text(r,'utf8')
