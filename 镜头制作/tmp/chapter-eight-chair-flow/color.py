from finish import *
import numpy as np, cv2 as cv
for k in (0,57,205,355):
 im=cv.imread('qa-%d.png'%(130640+k))
 src=cv.imread(f'final/{k:03}.png')
 video=cv.VideoCapture(str(preview));video.set(1,k);ret,oc=video.read();video.release()
 f=np.frombuffer(sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',preview,'-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24','-f','rawvideo','-']),np.uint8).reshape(im.shape)
 print(k,'PR vs RGB source/BT709/OpenCV', [round(float(cv.absdiff(im,a)[:955,330:].mean()),3) for a in [src,f,oc]], 'panel',cv.absdiff(im,f)[165:479,:320].mean().round(2))
 print('BGR',np.round([np.mean(a[:955,330:],axis=(0,1)) for a in [im,src,f,oc]],1))