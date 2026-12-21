from pathlib import Path
import subprocess as sp
import re,json
d=Path(__file__).resolve().parent
root=d/'type'
root.mkdir(exist_ok=True)
# Individual baselines keep the unchanged terms fixed throughout the derivation.
items={
    'warmup':r'u',
    'connection':r'\widetilde{\Gamma}^{\rho}{}_{\mu\nu}=\Gamma^{\rho}{}_{\mu\nu}-\delta^{\rho}_{\mu} A_\nu-\delta^{\rho}_{\nu} A_\mu+g_{\mu\nu} A^\rho',
    'curvature':r'\widetilde R^{\rho}{}_{\sigma\mu\nu}=\partial_\mu\widetilde\Gamma^\rho{}_{\nu\sigma}-\partial_\nu\widetilde\Gamma^\rho{}_{\mu\sigma}+\widetilde\Gamma^\rho{}_{\mu\lambda}\widetilde\Gamma^\lambda{}_{\nu\sigma}-\widetilde\Gamma^\rho{}_{\nu\lambda}\widetilde\Gamma^\lambda{}_{\mu\sigma}',
    'zero':r'=0',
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