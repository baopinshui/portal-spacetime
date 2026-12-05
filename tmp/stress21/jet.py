from pathlib import Path
import base64, io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.colorbar import ColorbarBase
from matplotlib.colors import Normalize
from matplotlib import patheffects as pe
import numpy as np
root=Path('tmp/stress21')
lut=matplotlib.colormaps['jet'](np.arange(256),bytes=True)
data=base64.b64encode(lut.tobytes()).decode()
html=(root/'desk.html').read_text(encoding='utf-8-sig')
html=html.replace('uniform float stressGain;', 'uniform sampler2D stressPalette;uniform float stressGain;')
html=html.replace(' gridStrength stressGain ', ' gridStrength stressPalette stressGain ')
assert ' stressPalette ' in html
a=html.index('    vec3 redInk=')
b=html.index('\n  }',a)
html=html[:a]+'''    float index=floor((1.-minusKrel)*255.+.5);
    vec3 inkColor=texelFetch(stressPalette,ivec2(int(index),0),0).rgb;
    paper=mix(paper,inkColor,cap*stressGain);'''+html[b:]
html=html.replace('  paperTexture(gl);',f'''  const colors=Uint8Array.from(atob('{data}'),ch=>ch.charCodeAt(0));
  gl.activeTexture(gl.TEXTURE4);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,256,1,0,gl.RGBA,gl.UNSIGNED_BYTE,colors);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
  gl.uniform1i(U.stressPalette,4);gl.activeTexture(gl.TEXTURE0);
  paperTexture(gl);''')
(root/'desk.html').write_text(html,encoding='utf-8')

fig=plt.figure(figsize=(2.34,4.05),dpi=100,facecolor='none')
ax=fig.add_axes([.14,.07,.12,.68])
bar=ColorbarBase(ax,cmap=matplotlib.colormaps['jet'],norm=Normalize(-1,0),ticks=[-1,-.5,0])
bar.set_ticklabels(['−1','−0.5','0'])
bar.outline.set_edgecolor('#f9f4e3');bar.outline.set_linewidth(1.15)
ax.tick_params(labelsize=19, colors='white',length=6,width=1.4,pad=9)
f=FontProperties(fname='C:/Windows/Fonts/msyhbd.ttc')
labels=[fig.text(.09,.91,'静能密度',fontproperties=f,fontsize=22,color='white'),
        fig.text(.09,.79,r'$\varepsilon\,/\,|\varepsilon_{\min}|$',fontsize=21,color='white'),*ax.get_yticklabels()]
for obj in labels: obj.set_path_effects([pe.withStroke(linewidth=3,foreground='#29312e')])
buf=io.BytesIO();plt.savefig(buf,format='png',dpi=100,transparent=True);plt.close(fig)
b64=base64.b64encode(buf.getvalue()).decode()
js=(root/'scene.js').read_text(encoding='utf-8-sig')
js=js.replace(' window.drawNext=k=>',f" const scaleBar=new Image();scaleBar.src='data:image/png;base64,{b64}';window.stressLegendReady=scaleBar.decode();\n window.drawNext=k=>")
js=js.replace('   ctx.save();ctx.globalAlpha=ease(1021','   ctx.save();ctx.globalAlpha=window.paperState.stressGain;ctx.drawImage(scaleBar,1576,371);ctx.restore();\n   ctx.save();ctx.globalAlpha=ease(1021')
(root/'scene.js').write_text(js,encoding='utf-8')
js=(root/'render.cjs').read_text(encoding='utf-8-sig').replace("const check=","await ev('window.stressLegendReady');\nconst check=").replace("dir,'fixed.mp4'","dir,'jet.mp4'")
(root/'render.cjs').write_text(js,encoding='utf-8')
p=Path('剪辑/分镜/门框能动张量.py')
s=p.read_text(encoding='utf-8-sig')
s=s[:s.index('        en=row')]+'''        stats=fit(row(words("门框"),tex(r"\varepsilon=\frac{c^4 K}{8\pi G_3}<0,\qquad p_1=p_2=0",size=42)),LOWER)
        to(586,TransformMatchingTex(diag,result),FadeOut(Krow),FadeIn(stats,shift=UP*.07))
        to(725)
        to(766,FadeOut(result),FadeOut(stats))
        to(1067)
'''.replace('\x0barepsilon','\\varepsilon').replace('\x0crac','\\frac')
p.write_text(s.replace('RED, GREEN, BLUE = "#FF7479", "#85E2A3", "#78BBFF"\n',''),encoding='utf-8')
