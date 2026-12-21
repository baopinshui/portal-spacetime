"""Typeset ink for the paper diagram and cross-check it against the drawn section."""
from pathlib import Path
import base64,io,json,math
import matplotlib
matplotlib.use('Agg')
from matplotlib import rc_context
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.font_manager import FontProperties
from PIL import Image

w=Path(__file__).resolve().parent
field=json.loads((w/'section.json').read_text('utf8'))
D,V=field['D'],field['V']
omega=V/D
for row in field['rows']:
    for point in row:
        r=D+point['x']
        vin=omega*r
        # The common rest energy drops out of the stationary low-speed Hamiltonian.
        vout=math.sqrt(vin**2-omega**2*(r*r-D*D))
        assert abs(vout-point['out'])<1e-12
        assert abs(vout-vin-point['change'])<1e-12
        assert abs(V*(1-r/D)-point['change'])<1e-12
    gradient=(row[-1]['change']-row[0]['change'])/(row[-1]['x']-row[0]['x'])
    assert abs(gradient+V/D)<1e-12

lines=[
    ('radii',r'尘埃轴距 $r$，$v_{\rm in}=\omega r$'+'      '+r'门心轴距 $D$，$V=\omega D$','#26363b'),
    ('energy',r'低速能量守恒'+'   '+r'$v_{\rm out}^{2}=v_{\rm in}^{2}-\omega^{2}(r^{2}-D^{2})=V^{2}$','#26363b'),
    ('jump',r'$\Delta v_n=v_{\rm out}-v_{\rm in}=V\!\left(1-\dfrac{r}{D}\right),\qquad \dfrac{\partial\,\Delta v_n}{\partial r}=-\dfrac{V}{D}$','#125c7a'),
]
def ink(tex,color):
    fig=Figure(figsize=(13,.95),dpi=220)
    FigureCanvasAgg(fig)
    fig.patch.set_alpha(0)
    fig.text(.025,.46,tex,fontproperties=FontProperties(fname='C:/Windows/Fonts/msyh.ttc',size=28),
             va='center',color=color)
    raw=io.BytesIO();fig.savefig(raw,format='png',transparent=True,bbox_inches='tight',pad_inches=.03)
    im=Image.open(raw).convert('RGBA');im=im.crop(im.getchannel('A').getbbox())
    out=io.BytesIO();im.save(out,format='PNG')
    # Convert all three glyph runs at the same scale, preserving real subscripts and fractions.
    return {'width':im.width,'height':im.height,'src':'data:image/png;base64,'+base64.b64encode(out.getvalue()).decode('ascii')}
with rc_context({'mathtext.fontset':'stix'}):
    assets={name:ink(tex,color) for name,tex,color in lines}
(w/'derivation-ink.json').write_text(json.dumps(assets,separators=(',',':')),'utf8')
print([(name,a['width'],a['height']) for name,a in assets.items()])
