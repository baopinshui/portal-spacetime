from finish import *
import cv2 as cv,numpy as np
from montage import montage
sys.path.insert(0,str(d.parent/'chapter-six-intuition'))
import os
os.chdir(project)
from captions import captions
os.chdir(d)
a=captions(project/'剪辑'/'传送门.prproj');b=captions(d/'before-live.prproj')
assert a==b
print('captions unchanged',len(a),[x for x in a if x[0]==130640])
files=sorted(d.glob('qa-*.png'))
assert len(files)==16,len(files)
for k in [130639,130996]:
    assert np.array_equal(cv.imread(f'before-{k}.png'),cv.imread(f'qa-{k}.png'))
print('surrounding frames preserved')
montage(files,'pr.jpg',349,4)

delta=[]
for file in files[1:-1]:
    k=int(file.stem.split('-')[-1])-130640
    frame=np.frombuffer(sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',preview,'-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24','-f','rawvideo','-']),np.uint8).reshape(1080,1920,3)
    actual=cv.imread(str(file))
    src=cv.imread(f'final/{k:03}.png')
    assert cv.absdiff(actual,src)[:950,330:].mean()<2.5
    err=cv.absdiff(frame,actual)
    delta.append([k,err[:950].mean(),err[161:478,0:310].mean()])

print('PR vs reference',np.round(np.array(delta).max(0),2))
assert np.max(np.array(delta)[:,1])<5
plate=np.hstack([cv.imread(f'qa-{k}.png')[152:495,:322]for k in [130640,130845,130995]])
cv.imwrite('pr-panels.png',plate)
