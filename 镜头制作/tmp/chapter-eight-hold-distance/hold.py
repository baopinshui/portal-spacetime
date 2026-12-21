from shotcut import *
import shutil
prev=work.parent/'chapter-eight-upright'
def shoot():
    cam=Camera(2)
    old=prev/'raw'
    t=time.perf_counter()
    for k in range(451,951):
        if (raw/f'{k}.rgb').exists():continue
        rgb,stats=cam.frame(k)
        cache(k,rgb,stats)
        if k%50==0:print(k,round(time.perf_counter()-t,3),stats,flush=True)
    distances=[]
    for k in range(486,951):
        eye,_,_,fov=camera(k)
        distances.append([np.linalg.norm(eye-V([-12.8-.65*e(486,460,625),0.,0.])),eye[1],fov])
    print('range',np.min(distances,axis=0),np.max(distances,axis=0))
    assert np.ptp(distances,axis=0).max()<1.e-10
if __name__=='__main__':shoot()
