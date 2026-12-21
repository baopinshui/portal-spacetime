from PIL import Image
from matplotlib import mathtext,rcParams
from matplotlib.font_manager import FontProperties
import io
rcParams.update({'mathtext.fontset':'cm','font.family':'serif'})
def tex(s,w,h):
    buf=io.BytesIO()
    mathtext.math_to_image('$'+s+'$',buf,dpi=216,format='png',prop=FontProperties(size=128))
    im=Image.open(buf).convert('L').point(lambda p:255-p)
    im=im.crop(im.getbbox())
    im=im.resize((w,h),Image.Resampling.LANCZOS)
    slot=Image.new('L',(3864,2808))
    slot.paste(im,((3864-w)//2,(2808-h)//2))
    return slot
def contours(mask):
    import cv2,numpy as np
    # Retain the old print coordinates exactly. The three channels share a central crop.
    block=np.asarray(mask.crop((1164,1052,2700,1756)))
    assert block[:16].max()==block[-16:].max()==block[:,:16].max()==block[:,-16:].max()==0
    inside=(cv2.resize(block,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)>=128).astype(np.uint8)
    signed=cv2.distanceTransform(inside,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)-cv2.distanceTransform(1-inside,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    signed-=np.sign(signed)*.5
    edge=cv2.resize(signed,(1536,704),interpolation=cv2.INTER_AREA)/3
    return Image.fromarray(np.clip(np.rint(edge*16+128),0,255).astype(np.uint8))
def prepare(prev,d):
    old=Image.open(prev/'metric.png').convert('L')
    # The second label is sampled in the oriented chart of the field arrow.
    changed=tex(r'\nabla_{\lambda}g_{\mu\nu}=2A_{\lambda}\,g_{\mu\nu}',1370,184)
    a=tex(r'A_{\mu}',856,552)
    Image.merge('RGB',tuple(map(contours,(old,changed,a)))).save(d/'print.png')