from pathlib import Path
d=Path('tmp/chapter-five-acceleration');motion=Path('tmp/chapter-five-motion-history');charts=Path('tmp/chapter-five-comoving-charts')
p=motion/'build.py';s=p.read_text('utf8').replace("'a':'a','beta':r'\\beta'","'acc':r'\\mathbf{a}','omegaDot':r'\\dot{\\boldsymbol{\\omega}}'").replace("k in ('a','beta')","k=='omegaDot'");p.write_text(s,'utf8')
p=motion/'shot.js';s=p.read_text('utf8')
s=s.replace('commaGap+widths.spin;','commaGap+widths.spin+widths.comma+commaGap+widths.acc;').replace('    const historyX=','    const accX=spinX+widths.spin+widths.comma+commaGap;\n    const historyX=')
s=s.replace("['spin',spinX]])","['spin',spinX],['acc',accX]])").replace("glyph(ctx,'close',left+w-widths.close,lower);","glyph(ctx,'comma',spinX+widths.spin,lower);\n    glyph(ctx,'close',left+w-widths.close,lower);")
s=s.replace("'角速度','运动历史'","'角速度','加速度','运动历史'").replace("'#e8bb72','#c5a9db'","'#e8bb72','#a6c9f7','#c5a9db'").replace('spinX+widths.spin/2,historyX','spinX+widths.spin/2,accX+widths.acc/2,historyX')
s=s.replace('[mix(675,766,collapse),mix(882,979,collapse),mix(1060,1161,collapse),1269]','[mix(630,700,collapse),mix(814,892,collapse),mix(971,1050,collapse),mix(1121,1202,collapse),1288]').replace('i===3?ap:1','i===4?ap:1')
a=s.index("      const first='*");z=s.index('ctx.restore();',a)
s=s[:a]+"""      const first='* 观众可自行思考为何无需',space=7;
      const tw=ctx.measureText(first).width,total=tw+space+widths.omegaDot;
      ctx.setTransform(overlayScale,0,0,overlayScale,1357,733);
      const x=-total/2;
      noteText(ctx,first,x,0);glyph(ctx,'omegaDot',x+tw+space,0);"""+s[z:];p.write_text(s,'utf8')
p=charts/'build.py';s=p.read_text('utf8')
a=s.index("    'minkowski'");z=s.index("    'metric'",a)
s=s[:a]+r"""    'lapse': r'\mathrm{d}s^2=-c^2\!\left(1+\frac{\mathbf{a}(\tau)\,\cdot\,\mathbf{r}}{c^2}\right)^{\!2}\mathrm{d}\tau^2',
    'spatial': r'+\,\mathrm{d}x^2+\mathrm{d}y^2+\mathrm{d}z^2',
    'mixed': r'+\,2(\boldsymbol{\omega}\times\mathbf{r})\cdot\mathrm{d}\mathbf{r}\,\mathrm{d}\tau',
    'time': r'+\,|\boldsymbol{\omega}\times\mathbf{r}|^2\,\mathrm{d}\tau^2',
    'zero': r'\boldsymbol{\omega}=0',
"""+s[z:];p.write_text(s,'utf8')
p=charts/'shot.js';s=p.read_text('utf8').replace("'minkowski','mixed'","'lapse','spatial','mixed'").replace('0,330','0,377').replace(',960,330',',960,377')
a=s.index('    const x=480+side*960');z=s.index('    leaders(side',a)
s=s[:a]+"""    const x=480+side*960,scale=Math.min(.73,864/images.lapse.width);
    glyph('lapse',x,89,form,scale);
    glyph('spatial',x,165,form,scale);
    if(side===0){
      glyph('mixed',x,230,form*ease(k,lockStart+4,lockStart+30),scale);
      glyph('time',x,291,form*ease(k,lockStart+25,lockStart+51),scale);
    }else glyph('zero',x,230,form*ease(k,lockStart+4,lockStart+30),scale);
"""+s[z:];p.write_text(s,'utf8')
