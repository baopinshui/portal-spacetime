from lowdata import *
import inspect
from PIL import Image
new=['第八节_凝胶门内径向_断面撤出.mp4','第八节_低速凝胶撕裂_正俯视.mp4']
def head(i):
 u=e(i,39,136)*(1-e(i,217,315))
 return edge+mix(V([-.119,4.3,.496-.00081*i]),V([-.067,2.35,.025]),u)
def span(i):
 return size*(head(i)[1]-edge[1])/4.3
size=1.36
def overlay(pic,k):
 # Same material parameters and colour scale as the preceding high-speed shots.
 params(pic,2108,.09,2)
 paste(pic,colorbar(),(9,20))
code=inspect.getsource(params).replace('def params(im,k,a,c):','def params_low(im,k,a,c):').replace("add('初速：3 m/s',576,981<=k<1011,e(k,968,988))","add('初速：10 cm/s',576,k<2139)").replace("any(j<=k<j+30 for j in cuts[4:7])","k<2139")
exec(code)
def change(k,cam):
 if k<2035:return frame(k,cam)
 p,a,c,t,_,top,_=program(k)
 f=1-e(k,2035,2055)
 v=e(k,2055,2108)
 top=mix(top,head(0),v)
 x=round(960*(1+v))
 rgb,st=cam.view(p,top,mix(width,size,v),x/1920,c if f>0 else -1,t)
 if 0<f<1:
    bare,other=cam.view(p,top,mix(width,size,v),x/1920,-1,t)
    rgb=cv2.addWeighted(rgb,f,bare,1-f,0)
    st=np.maximum(st,other)
 im=Image.fromarray(rgb)
 overlay(im,k)
 draw_divider(im,x,k-slide,exit_frame=2108-slide)
 return im,st
def shot(i,cam):
 pose=program(2108)[0]
 t=(i+70)/60
 u=e(i,0,18)
 rgb,st=cam.view(pose,head(i),span(i),1.,0 if i else -1,t)
 if 0<u<1:
    bare,other=cam.view(pose,head(i),span(i),1.,-1,t)
    rgb=cv2.addWeighted(rgb,u,bare,1-u,0)
    st=np.maximum(st,other)
 im=Image.fromarray(rgb)
 params_low(im,2109+i,.09,0)
 paste(im,colorbar(),(9,20))
 return im,st
def test():
 cam=Scene(1)
 keys=[2035,2055,2081,2108,0,22,64,90,105,133,164,191,225,267,323]
 out=Image.new('RGB',(1440,270*5))
 for j,i in enumerate(keys):
    if i<400 and not (wd/'states'/f'{i+70}.npz').exists():continue
    tic=time.time()
    pic,st=(change if i>400 else shot)(i,cam)
    print(i,time.time()-tic,st,flush=True)
    pic.save(wd/f's{i}.jpg',quality=96)
    out.paste(pic.resize((480,270)),(480*(j%3),270*(j//3)))
    out.save(wd/'trial.jpg',quality=95)
if __name__=='__main__':test()
