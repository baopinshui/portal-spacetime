from path import *
def bounds(k):
 r,c,_=path(k); eye=np.array(r['eye'])
 f=tan(radians(r['hfov']/2))
 d=np.array([[f*s,.5625*f*t,1] for s in [-1,1] for t in [-1,1]])@np.array(r['basis']).reshape(3,3)
 A=np.array([cos(phi0),sin(phi0),0]);B=np.array([sin(phi0),-cos(phi0),0])
 u=-(eye@B)/(d@B)
 p=eye+u[:,None]*d
 return np.array([u.min(),min(p@A)-1,9-max(p@A),min(p[:,2]),8-max(p[:,2])])
if __name__=='__main__':
 for i in range(208,219):print(i,np.round(bounds(i-.2),2))
