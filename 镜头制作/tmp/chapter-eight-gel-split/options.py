from stereo import *
def compare():
 cam=Scene(1);out=Image.new('RGB',(1200,5*270))
 for row,t in enumerate([-.09,.08,.21,.39,.72]):
    z=.73-3*t
    for j in range(5):
        c=int(j>2)
        p=[V([0.,0.,z]),V([10.3,0.,-z]),V([10.3,0.,-z]),V([.73-3*t+10.3,0.,0.]),V([.73-3*t+10.3,0.,0.])][j]
        off=V([[1.04,.76,-1.24],[1.04,.76,1.24],[.83,.76,1.3],[-1.06,.77,-1.15],[-1.18,.7,-.86]])[j]
        q=edge+p;pose=look(q+off,q+off*V([0.,-.04,0.]),97.)
        im,st=cam.view(pose,edge+V([-.52,4.3,0.]),3.6,.5,c,t)
        out.paste(Image.fromarray(im).crop((960,0,1920,1080)).resize((240,270)),(240*j,row*270))
 out.save('choose.jpg',quality=95)
compare()
