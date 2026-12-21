from replay import *
sys.path.insert(0,str(tmp/'chapter-eight-curvature-clock'))
import compose_shot as old
from PIL import ImageFilter
from 分割线 import draw_divider
plate=Image.open(here/'gate.png').convert('RGB')
info=old.prior.group([('光速：5 m/s',0),('相机四速：视作静态观者',32),('频移：关',64),('光路：零测地线',96),
                      ('门对：R=2 m',136),('a=0.3 m  h≈0.191 m',168),('双门：静止',208)])
def blurred(im,sigma):
    if sigma<.02:return im
    if sigma<=5:return im.filter(ImageFilter.GaussianBlur(sigma))
    sm=im.resize((960,540),Image.Resampling.BILINEAR)
    return sm.filter(ImageFilter.GaussianBlur(sigma/2)).resize((1920,1080),Image.Resampling.BILINEAR)
def frame(k):
    split_end=214
    mix=smooth(k,6,split_end)
    out=smooth(k,525,611)
    fog=smooth(k,0,43)*(1-out)
    if mix<1:
        # Continue the live clock hands from the previous frame, including both local clock rates.
        src=old.right.copy()
        src.paste(old.right,(336,0))
        src.paste(old.left(265+k))
        draw_divider(src,960,k+289,exit_frame=split_end+289)
        if k==0:assert src.tobytes()==old.frame(265).tobytes()
        scene=Image.blend(src,plate,mix)
    else:scene=plate
    scene=blurred(scene,22*fog)
    if fog:scene=Image.blend(scene,Image.new('RGB',plate.size),.18*fog)
    else:scene=scene.copy()
    opacity=smooth(k,586,614)
    if opacity:scene.paste(info,(13,165),old.prior.opacity(info,opacity))
    return scene
if __name__=='__main__':
    if '--look' in sys.argv:
        sheet=Image.new('RGB',(1440,810))
        for i,k in enumerate([0,20,76,176,300,550,580,604,663]):
            im=frame(k)
            if k<n:
                pic=Image.fromarray(list(replay(k,1))[0])
                area=im.crop((187,104,1733,976))
                im.paste(Image.blend(area,pic,fade(k)),(187,104))
            sheet.paste(im.resize((480,270),Image.Resampling.LANCZOS),(i%3*480,i//3*270))
        sheet.save(here/'scout.jpg',quality=95)
    else:
        with encoder(export/bg,end-start) as p:
            for k in range(end-start):
                if not (214<k<=525 or k>614):data=frame(k).tobytes()
                p.write(data)
