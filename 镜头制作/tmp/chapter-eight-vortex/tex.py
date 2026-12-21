from pathlib import Path
import subprocess as sp
import re,json
d=Path(__file__).resolve().parent
root=d/'type'
root.mkdir(exist_ok=True)
# Individual baselines keep the unchanged terms fixed throughout the derivation.
items={
'metric':r'ds^2=-c^2dt^2+dr^2+r^2\,d\varphi^2+dz^2',
'A':r'A_\mu',
'field':r'A_\mu=',
'zero':r'0',
'values':r'\left(0,\,0,\,-\frac{\ln 2}{2\pi},\,0\right)',
'left':r'\widetilde{\nabla}_{k}k',
'right':r'g(k,k)',
'rel':r'=0',
'mid':r'=\nabla_k k-2A(k)\,k',
'add':r'+',
'raised':r'A^\sharp',
'then':r'\Longrightarrow\quad \nabla_k k=2A(k)\,k',
'parallel':r'\parallel k',
}
if __name__=='__main__':
    tex=r'''\documentclass[10pt]{article}
\usepackage{amsmath,amssymb}
\pagestyle{empty}
\begin{document}
'''+ '\n'.join(r'\setbox0=\hbox{$\displaystyle '+x+r'$}\ht0=0pt\dp0=0pt\shipout\box0\stepcounter{page}' for x in items.values())+r'\end{document}'
    (root/'glyphs.tex').write_text(tex,'ascii')
    sp.run(['latex','-interaction=nonstopmode','-halt-on-error','glyphs.tex'],check=True,cwd=root,capture_output=True)
    out=sp.check_output(['dvipng','-D','1800','-T','tight','-bg','Transparent','-fg','rgb 1 1 1','--truecolor','--height','--depth','--width','-o','g%d.png','glyphs.dvi'],cwd=root).decode()
    print(out)
    rows=re.findall(r'\[(\d+)([^\]]+)\]',out)
    layout={}
    for num,body in rows:
        marks={k:int(v) for k,v in re.findall(r'(depth|height|width)=(-?\d+)',body)}
        layout[list(items)[int(num)-1]]={'name':'g'+num+'.png',**marks}
    assert len(layout)==len(items)
    (root/'layout.json').write_text(json.dumps(layout,indent=1))