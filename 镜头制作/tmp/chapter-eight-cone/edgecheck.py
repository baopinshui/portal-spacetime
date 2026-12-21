from finish import *
from math import *
def contour(k,w=1920,fold=0):
    orbit=ease(k,-50,214);take=ease(k,171,302)
    theta=radians(32-57*orbit+25*take)
    phi=radians(40+38*ease(k,-6,151)-43*take)
    D=15.4-4.13*ease(k,-12,157)+2.03*take
    outward=np.array([sin(theta)*cos(phi),-cos(theta)*cos(phi),sin(phi)])
    up=np.array([-sin(theta)*sin(phi),cos(theta)*sin(phi),cos(phi)])
    right=np.array([cos(theta),sin(theta),0])
    focus=np.array([-.48*(1-orbit),-.18*(1-orbit),1.05+.33*orbit+.48*ease(k,152,222)-.39*take])
    S=pi*(.9-.155);z=.055+.31+sqrt(S*S-.9**2)
    t=np.linspace(-pi/2,pi/2,81)
    p=np.array([(sign*(2.16+1.62*cos(q)),sign*1.62*sin(q),z) for sign in [1,-1] for q in t])-focus
    if fold:p=np.array([(-4.48,y,.055 if fold==1 else z) for y in (-2.60,2.60)])-focus
    size=9*w/32
    return np.rint(np.array([w/2,size])+size/tan(radians(20))*np.stack([p@right,-p@up],1)/(D-p@outward)[:,None]).astype(np.int32)
def test(img,k,fold=0):
    border=contour(k,img.shape[1],fold)
    x,y,w,h=cv2.boundingRect(border)
    x1,y1=max(0,x-4),max(0,y-4)
    c=img[y1:y+h+4,x1:x+w+4]
    if not c.size:return 0
    mask=np.zeros(c.shape[:2],np.uint8)
    cv2.polylines(mask,[border-[x1,y1]],True,255,5)
    blue,green,red=cv2.split(c)
    return np.count_nonzero((cv2.subtract(green,red)>5)&(mask>0))
if __name__=='__main__':
    v=[];bottom=[];top=[]
    for k in range(-56,195):
        p=d/'continuous'/f'{k}.png'
        img=still(p)
        v.append(test(img,k))
        bottom.append(test(img,k,1));top.append(test(img,k,2))
    print("fold seam pixels under/over",sum(bottom),sum(top))
    print('stock rim pixels',sum(v),'peak',max(v),'at',np.argmax(v)-56)
    print('primer',[(k,cv2.absdiff(still(d/'stock'/f'{k}.png'),still(d/'frames'/f'{k}.png')).mean()) for k in (290,302,379,455,510,555)])
