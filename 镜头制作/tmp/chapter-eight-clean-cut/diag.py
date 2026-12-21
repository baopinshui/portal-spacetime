import shotcut as s
from shotcut import *
s.shader=lambda:shader().replace('if(!done&&invalid==0)invalid=3;', 'if(!done&&invalid==0){invalid=3;frag=vec4(q,float(chart));stats=vec4(v,10.+float(hops));return;}')
cam=Camera(2)
cam.get=lambda n:None
for k in [177.88,178.12]:
    cam.frame(k)
    d=np.frombuffer(cam.fbo.read(components=4,attachment=1,dtype='f4'),np.float32).reshape(2160,3840,4)
    idx=np.argwhere(d[:,:,3]>2.)
    print(k,len(idx))
    for y,x in idx[:5]:
        print(y,x,d[y,x],np.frombuffer(cam.fbo.read(viewport=(int(x),int(y),1,1),components=4,dtype='f4'),np.float32))
