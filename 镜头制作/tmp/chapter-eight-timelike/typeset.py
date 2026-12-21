from pathlib import Path
import subprocess as sp
import re,json
d=Path(__file__).resolve().parent
root=d/'type'
root.mkdir(exist_ok=True)
# Individual baselines keep the unchanged terms fixed throughout the derivation.
items={
    'warmup':r'u',
    'def':r'\widetilde{\nabla}_u u=0',
    'metric':r'g(u,u)<0',
    'field':r'A=-\dfrac{\ln 2}{2\pi}\,\mathrm{d}\varphi',
    'rest':r'v_0=0',
    'acc':r'\dfrac{\mathrm{d}^2\vec{x}}{\mathrm{d}t^2}=-\dfrac{\ln 2}{2\pi r}\,(',
    'c2':r'c^2',
    'v2':r'-\,v^2)\,\hat{\boldsymbol{e}}_\varphi',
    'speed':r'v^2=c^2\!\left(1-2^{(\varphi-\varphi_0)/\pi}\right)',
    'a0':r'a_0=\dfrac{\ln 2}{2\pi\cdot 1.95}',
    'light':r'(299\,792\,458)^2',
    'approx':r'\approx',
    'value':r'5.08\times 10^{15}',
    'unit':r'\mathrm{m/s^2}',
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