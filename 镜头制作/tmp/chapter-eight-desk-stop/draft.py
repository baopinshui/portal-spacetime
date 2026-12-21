from finish import *
import cv2 as cv
from montage import montage
out=here/'draft'
out.mkdir(exist_ok=True)
def composite(k):
    j=int(k>=cut)
    buf=sp.check_output([ff,'-v','error','-ss',str((k-segments[j][0])/60),'-i',panelfiles[j],'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'])
    p=Image.frombytes('RGBA',(1920,1080),buf)
    im=Image.fromarray(frame(k)[:,:,::-1])
    im.paste(p,(0,0),p)
    im.save(out/f'{k:03d}.png')
if __name__=='__main__':
    for k in [0,70,212,330,390,465,512,536,556,592,640,660,672,673,690,709,725,730,735,740,745,755,765,766,790,858]:
        if (here/'full'/f'{k:03d}.png').is_file() and not (out/f'{k:03d}.png').is_file():composite(k)
    montage(sorted(out.glob('*.png')),'draft.jpg',380,4)
