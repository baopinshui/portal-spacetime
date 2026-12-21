from nullview import *
from scipy.ndimage import gaussian_filter1d
def shoot():
    cam=Optics(2)
    data=[]
    view=wd/'raw'
    for k in range(256,freeze+1):
        img,stats=cam.image(k,2)
        img.tofile(view/f'{k}-2.rgb')
        m=np.frombuffer(cam.fbo.read(viewport=(0,0,696,696),attachment=1,components=4,dtype='f4'),np.float32).reshape(696,696,4)
        data.append([k,*stats,float(np.log(m[::4,::4,3]).mean())])
    gain=np.exp(-3*gaussian_filter1d(np.array(data)[:,-1],3))
    sheet=Image.new('RGB',(1000,800))
    for i,g in enumerate(gain):
        k=i+256
        img,stats=cam.image(k,2,float(g))
        img.tofile(view/f'{k}-3.rgb')
        data[i].append(g)
        if k%8==0 or k==freeze:
            j=i//8
            print(k,lens(k,2)[3],g,stats,flush=True)
            sheet.paste(Image.fromarray(img).resize((200,200),Image.Resampling.LANCZOS),(200*(j%5),200*(j//5)))
    sheet.save(wd/'detail.jpg',quality=94)
    np.savetxt(wd/'inset.csv',data,delimiter=',')
if __name__=='__main__':shoot()
