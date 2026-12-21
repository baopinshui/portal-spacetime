from pathlib import Path
import subprocess, shutil
d=Path('tmp/desk-ab-packets')
s=Path('tmp/desk-solenoid/desk.html').read_text('utf-8-sig')
s=s.replace('const data=[],contacts=[],scale=', 'let data=[]; const contacts=[],scale=',1)
marker='  return {data:new Float32Array(data),count:data.length/12,deskCount,'
assert s.count(marker)==1
s=s.replace(marker,(d/'mesh.js').read_text('utf-8-sig')+'\n'+marker)
s=s.replace('if(material==5){','''if(material==12){
      vec3 normal=normalize(N),view=normalize(eye-world),lit=normalize(vec3(-.24,-.44,1.));
      float key=max(0.,dot(normal,lit)),glint=pow(max(0.,dot(normal,normalize(view+lit))),23.);
      color=vec4(surface.rgb*(.59+.41*key)+vec3(.23)*glint,1.);return;
    }
    if(material==5){''',1)
s=s.replace('environment=geometryBuffer(gl,true),depth=', 'environment=geometryBuffer(gl,true),abBuffer=geometryBuffer(gl,true),depth=',1)
marker="    if(window.chPass!=='bare')drawPaper();"
s=s.replace(marker,'''    if(window.abFrame!==undefined){
      const marks=window.abMesh(window.abFrame);
      if(marks.length){
        gl.bindVertexArray(abBuffer.vao);gl.bindBuffer(gl.ARRAY_BUFFER,abBuffer.buffer);
        gl.bufferData(gl.ARRAY_BUFFER,marks,gl.STREAM_DRAW);gl.drawArrays(gl.TRIANGLES,0,marks.length/12);
      }
    }
'''+marker)
(d/'desk.html').write_text(s,'utf8')
# Render math as transparent tightly cropped plates, preserving real superscripts.
expressions={
 'initial':r'\psi(s,t)=g(s,t)\,e^{\,i(ks-\omega t+\theta)}',
 'factor':r'e^{i\theta}', 'rest':r'\,g(s,t)\,e^{\,i(ks-\omega t)}', 'prefix':r'\psi(s,t)=',
 'delta':r'\Delta\varphi_{\mathrm{AB}}=\frac{q\,\Phi_B}{\hbar}=\frac{\pi}{2}'
}
from PIL import Image
for key,eq in expressions.items():
 tex=r'\documentclass[border=1pt]{standalone}\usepackage{amsmath,amssymb,xcolor}\begin{document}\color[HTML]{'+('82DEFF' if key=='factor' else 'FFFAEF')+r'}$\displaystyle '+eq+r'$\end{document}'
 (d/(key+'.tex')).write_text(tex,'ascii')
 subprocess.run(['pdflatex','-interaction=batchmode','-halt-on-error',key+'.tex'],cwd=d,stdout=subprocess.DEVNULL,check=True)
 subprocess.run(['pdftocairo','-png','-singlefile','-transp','-r','400',key+'.pdf',key],cwd=d,check=True)
 p=d/(key+'.png')
 im=Image.open(p).convert('RGBA')
 from PIL import ImageOps,ImageFilter
 ink=ImageOps.expand(im.crop(im.getbbox()),border=6,fill=(0,0,0,0))
 fat=Image.new('RGBA',ink.size,(130,222,255) if key=='factor' else (255,250,239))
 fat.putalpha(ink.getchannel('A').filter(ImageFilter.MaxFilter(3)))
 ink=fat
 keyline=Image.new('RGBA',ink.size,(16,29,40))
 keyline.putalpha(ink.getchannel('A').filter(ImageFilter.MaxFilter(5)))
 keyline.alpha_composite(ink)
 keyline.save(p)
 print(key,Image.open(p).size)
