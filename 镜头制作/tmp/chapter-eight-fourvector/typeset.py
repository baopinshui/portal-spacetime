from pathlib import Path
import subprocess as sp
import re,json
d=Path(__file__).resolve().parent
root=d/'type'
root.mkdir(exist_ok=True)
# Individual baselines keep the unchanged terms fixed throughout the derivation.
items={
    'origin':r'V^{\mu}\;\longmapsto\;S_{\gamma}\,V^{\mu}',
    'V':r'V',
    'mu':r'{}^{\mu}',
    'time':r'{}^{t}',
    'vec':r'\vec V',
    'factor':r'S_{\gamma}',
    'sign':r'\longmapsto',
    'open':r'(',
    'close':r')',
    'comma':r',',
    'integral':r'S_{\gamma}=\exp\!\left(\int_{\gamma} A_{\nu}\,\mathrm{d}x^{\nu}\right)',
    'expanded':r'(V^t,\,\vec V)\;\longmapsto\;(S_{\gamma}\,V^t,\,S_{\gamma}\,\vec V)',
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