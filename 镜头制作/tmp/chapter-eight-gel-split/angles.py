from overlay import *
def sample():
 cam=Scene(1)
 sheet=Image.new('RGB',(1440,270*6))
 for c in range(3):
    for it,t in enumerate([.25,.59]):
        base=V([[0.,0.,.73-3*t],[-.73+3*t,0.,0.],[.695-3*t,0.,0.]])[c]
        head=edge+V([-.52,4.3,.0])+base*.57
        for j in range(4):
            x=(1 if j<2 else -1);z=-1 if j%2==0 else 1
            p=base.copy()
            if j>=2:p[0]=10.3-p[0];p[2]*=-1
            delta=V([[1.17*x,.85,1.08*z],[1.03*x,.82,1.13*z],[-1.03*x,.82,1.13*z]])[c]
            eye=edge+p+delta
            pose=look(eye,edge+p,103.)
            im,st=cam.view(pose,head,3.6,.5,c,t)
            print(c,t,j,st,flush=True)
            img=Image.fromarray(im)
            if j==0:sheet.paste(img.resize((480,270)),(0,(2*c+it)*270))
            else:sheet.paste(img.crop((960,0,1920,1080)).resize((240,270)),(240+j*240,(2*c+it)*270))
            if j==3:sheet.save(w/'angles.jpg',quality=96,subsampling=0)
if __name__=='__main__':sample()
