from pathlib import Path
import numpy as np,json
def measure(path):
    f=[a[len(a)//2] for a in json.loads(Path(path).read_text())]
    E=np.array([x['eye'] for x in f]); V=np.array([x['chair']['pos'] for x in f]); A=np.array([x['basis'] for x in f]).reshape(-1,3,3)
    a,b,c,g=[np.rad2deg(np.unwrap(np.arctan2(y[:,1],y[:,0]))) for y in (E,V,A[:,2],V-E)]
    view=(A@(V-E)[:,:,None])[:,:,0];x,y,z=view.T
    F=960/np.tan(np.deg2rad([x['hfov'] for x in f])/2)
    result=np.c_[np.arange(356),a+360,b+360,c,g,view[:,2],np.linalg.norm(V-E,axis=1),960+F*x/z,540-F*y/z]
    print(path,'turns',np.round([a[-1]-a[0],b[-1]-b[0]],5))
    for name,v in [('eye',a),('yaw',c),('pitch',np.rad2deg(np.arcsin(A[:,2,2])))]:
        speed=np.diff(v)*60
        print(name,'peak/avg/sd',np.round([max(abs(speed)),np.mean(abs(speed[88:300])),np.std(abs(speed[88:300])),np.max(abs(np.diff(speed)))],2),'reversals',np.where(np.diff(np.sign(speed[:310]))!=0)[0][:10])
    return result
if __name__=='__main__':
    measure('../chapter-eight-chair/flight.json')
    r=measure('flight.json')
    np.set_printoptions(suppress=True)
    print('k,eye,chair,yaw,bearing,depth,distance,x,y')
    print(np.round(r[12:81:3],1))