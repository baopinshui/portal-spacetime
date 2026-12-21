import base64,io,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import mathtext,rc_context
from matplotlib.font_manager import FontProperties

w=Path(__file__).resolve().parent
labels={}
with rc_context({'mathtext.fontset':'stix'}):
    for key,formula in [('v1',r'\vec{v}_{\mathrm{out}}(x_1)'),('v2',r'\vec{v}_{\mathrm{out}}(x_2)'),
                        ('dx',r'x_2-x_1'),('A','A'),('B','B')]:
        out=io.BytesIO()
        mathtext.math_to_image('$'+formula+'$',out,prop=FontProperties(size=48),dpi=188,format='png',color='#142f41')
        from PIL import Image
        import numpy as np
        im=np.asarray(Image.open(out).convert('RGB'))
        # Recover antialiased ink coverage from matplotlib's white page.
        alpha=np.uint8(np.clip((255.-im[:,:,0])/(255.-20),0,1)*255)
        rgba=Image.new('RGBA',(im.shape[1],im.shape[0]),(20,47,65))
        rgba.putalpha(Image.fromarray(alpha))
        rgba=rgba.crop(rgba.getbbox()); out=io.BytesIO();rgba.save(out,'PNG')
        labels[key]='data:image/png;base64,'+base64.b64encode(out.getvalue()).decode()
(w/'labels.json').write_text(json.dumps(labels),'utf8')
