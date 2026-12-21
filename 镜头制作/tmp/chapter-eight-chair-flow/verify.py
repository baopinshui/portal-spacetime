from finish import *
import cv2 as cv, numpy as np
from montage import montage
def decode():
    cap=cv.VideoCapture(str(preview))
    last=None;changes=[];lumas=[]
    for i in range(356):
        ok,im=cap.read()
        assert ok,i
        thumb=cv.resize(im,(480,270),interpolation=cv.INTER_AREA)
        if i:changes.append(np.mean(cv.absdiff(last,thumb)))
        last=thumb
        lumas.append(thumb.mean())
        if i in [0,39,46,62,71,83,101,112,135,169,191,217,246,284,316,355]:
            cv.imwrite(f'check-{i:03}.jpg',cv.resize(im,(672,378),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,96])
        if i in [0,112,355]:cv.imwrite(f'panel-{i:03}.png',im[150:496,:322])
    assert not cap.read()[0]
    cap.release()
    print('luma',min(lumas),max(lumas))
    for i,j in [(0,51),(51,80),(80,120),(120,210),(210,315),(315,355)]:
        ar=np.array(changes[i:j])
        print(i,j,'peak',ar.max(),np.argmax(ar)+i+1)
    assert min(lumas)>45
    montage(sorted(Path('.').glob('check-*.jpg')),'checks.jpg',362,4)
    ims=[Image.open(p) for p in sorted(Path('.').glob('panel-*.png'))]
    pl=Image.new('RGB',(966,346))
    for j,im in enumerate(ims):pl.paste(im,(322*j,0))
    pl.save('panels.png')
if __name__=='__main__':decode()