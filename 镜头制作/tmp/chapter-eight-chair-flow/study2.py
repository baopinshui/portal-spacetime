from trajectory import *
print('k cam seat diff yaw follow off pitch distance pillar')
for i in range(0,2801,100):
    k=release+i/10
    p=location(T[i])[0]
    r=7.62--.6*smooth(k,57,100)-1.7*smooth(k,100,153)+1.6*smooth(k,153,198)-.75*smooth(k,237,322)
    eye=np.r_[dir2(ca[i])*r,2.44+2.60*smooth(k,57,234)]
    x,y,z=delta=p-eye
    v=delta[:2];l=np.clip(-v@eye[:2]/(v@v),0,1)
    yaw=atan2(y,x)
    a=path(T[i])[1]
    print('%3d'%k,' '.join('%5.1f'%v for v in (ca[i]/deg,a/deg,(ca[i]-a)/deg,yaw/deg, diff(yaw,ca[i]-pi)/deg,atan2(z,hypot(x,y))/deg,np.linalg.norm(delta),np.linalg.norm(eye[:2]+l*v))))
