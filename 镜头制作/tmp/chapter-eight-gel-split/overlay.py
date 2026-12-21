from stereo import *
from PIL import ImageDraw,ImageFilter
from functools import lru_cache
start=135820
cuts=[0,174,491,742,981,1357,1733,2109]
titles=['桌面退场回到门框','门框厚度标注','凝胶来向运镜','跟拍凝胶与材料参数','凝胶法向撞框','凝胶门外径向撞框','凝胶门内径向撞框']
rows=[[start+x,start+y,'第八节_'+z+'.mp4','',0] for x,y,z in zip(cuts,cuts[1:],titles)]
def prepare(k):
 a=.3-.21*e(k,92,191)
 eye,f,r,fov=sc.camera(950)
 x=e(k,27,202);v=e(k,381,692);s=e(k,426,681)
 base=edge+V([0.,a-.09,0.])
 close=base+V([-1.59,.35,.38])
 t=(k-1016)/380
 center=edge+V([0.,0.,.73-3*t])
 aim0=eye+f*8.7
 near=base+V([-.012,.04,0.])
 # The background keeps moving during the tracking shot.
 delta=V([-2.16,1.15,2.17])
 aim=mix(mix(aim0,near,x),center+V([-.17,-.092,0.]),s)
 eye=mix(mix(eye,close,x),center+delta,v)
 eye+=V([-1.36*sin(pi*v),.32*sin(pi*v),.23*sin(pi*v)])
 return look(eye,aim,mix(mix(fov,48.,x),56.,v)),a,(0 if k>=414 else -1),t
def params(im,k,a,c):
 def add(s,y,lit=False,u=1):
    if u>0:paste(im,prev.ink(s,lit),(13,165+y),u)
 def fmt(t):return f'{t:.3g}'
 add('光速：299792458 m/s',0,290<=k<=323)
 add('相机四速：视作静态观者',32)
 add('频移：开',64);add('光路：零测地线',96)
 add('门对：R=2 m',136)
 add('a='+fmt(a)+' m  h≈'+fmt(2*a/pi)+' m',168,92<k<221)
 add('双门：静止',208)
 group=['方块：连续介质（弹道凝胶）','边长：0.88 m','密度 ρ：1030 kg/m³','瞬时杨氏模量 E₀≈44.6 kPa','平衡剪切模量 μ：10 kPa','体积模量 K≈497 kPa','黏弹支路 μᵥ：5 kPa','松弛时间 τ：0.1 s','损伤起始应变 ε₀：10%','断裂能 G𝒇：10 J/m²']
 for i,s in enumerate(group):add(s,248+i*32,False,e(k,552+5*i,578+5*i))
 add('初速：3 m/s',576,981<=k<1011,e(k,968,988))
 add('方向：'+['法向','门外径向向内','门内径向向外'][max(0,c)],608,any(j<=k<j+30 for j in cuts[4:7]),e(k,976,996))
@lru_cache(1)
def dimension():
 pose=prepare(230)[0]
 eye,f,r,fov=pose
 def project(v):
    p=edge+V(v)-eye
    return V([960,540])+V([r@p,-np.cross(r,f)@p])*(960/tan(radians(fov*.5))/(p@f))
 A,B=[project([0,0,z]) for z in [-.09,.09]]
 n=unit(B-A);d=V([-n[1],n[0]])
 canvas=Image.new('RGBA',(1920*3,1080*3));dr=ImageDraw.Draw(canvas)
 def line(p,q,width,color):dr.line([tuple(3*p),tuple(3*q)],fill=color,width=width*3)
 for color,width in [((27,30,34,228),9),((255,250,228,255),4)]:
    line(A,B,width,color)
    for a,u in [(A,n),(B,-n)]:
        line(a-d*26,a+d*26,width,color)
        for sig in [1,-1]:line(a,a+21*u+sig*9*d,width,color)
 im=canvas.resize((1920,1080),Image.Resampling.LANCZOS)
 txt=rim.tex(r'2a=18\,\mathrm{cm}',61,(255,255,255))
 mid=(A+B)/2;xy=(round(mid[0])-txt.width//2,round(mid[1])-110)
 mask=Image.new('L',im.size);mask.paste(txt.getchannel('A'),xy)
 im.paste((28,30,36,255),(0,0,*im.size),mask.filter(ImageFilter.MaxFilter(9)))
 im.alpha_composite(txt,xy)
 return im
@lru_cache(1)
def desktop():return rim.frame(743)
