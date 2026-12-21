from scene import *
def features(t):
 m=pose(t+old);p=np.array(m['p']);g=hypot(1,*p)
 d=pts-np.array(m['eye']);n=d/np.linalg.norm(d,axis=1)[:,None]
 r=n+(1+(n@p)[:,None]/(1+g))*p
 q=r@np.array(m['basis']).reshape(3,3).T
 v=q[:,:2]/q[:,2,None]*960/tan(radians(m['hfov']/2))
 a,b,c,d=v[1:5];return np.r_[v[0],np.linalg.norm(a-b),degrees(atan2(*(a-b)[::-1])),np.linalg.norm(a-c)]
pts=np.array([world(x,y,1.52) for x,y in [(0,0),(.7,.55),(-.7,.55),(.7,-.55),(-.7,-.55)]])
if __name__=='__main__':
 for t in range(0,121,4):
    f=features(t);print(t,*np.round(f,1),'diff',*np.round((features(t+1)-f),2))
