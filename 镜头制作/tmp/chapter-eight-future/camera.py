from rig import *
from scipy.interpolate import CubicSpline
N=1409
cut=580
speed=2*pi/487
alpha=.12
omega=alpha*speed*60
v0=r0*omega
def spin(k):
 u=(k-469)/110
 if u<=0:return speed*ramp(k,74)
 if u>=1:return 2*pi+(k-579)*alpha*speed
 area=u-(1-alpha)*ramp(u,1)-.5*alpha*u**4*(35+u*(-84+u*(70-20*u)))
 return speed*(432+110*area)
def orbit(k):
 q=az0+spin(k)
 return O+np.array([r0*sin(q),.9,r0*cos(q)])
def wide(k):
 q=az0+spin(k)
 positive=lambda s:s+sqrt(s*s+.07)+.27-sqrt(.07)
 return 86.75+24.8*(positive(-sin(q))/positive(1.))**1.16
def span(t,a,b):return smooth((t-a)/(b-a))
knots=[
 [0,.34,.9,6.9],[1.6,1.31,.87,6.78],[3.3,2.06,.74,6.37],
 [4.8,2.47,.65,5.67],[5.8,2.56,.56,4.88],
 [7.2,2.04,.39,2.80],[8.32,1.06,.30,1.69],
 [9.7,-.22,.25,1.46],[11.4,-1.30,.20,1.55],[13.82,-1.76,.18,1.65]]
kt=np.array(knots)
path=CubicSpline(kt[:,0],kt[:,1:],axis=0,bc_type=((1,[v0*cos(az0),0,-v0*sin(az0)]),(1,[-.056,0,0])))
def frame(k):
 t=(k-579)/60
 p=orbit(k) if t<=0 else path(t)
 x,y,z=p;z-=.2
 look=span(t,-.99,.42)
 heading=az0+spin(k)-2*pi
 tilt=atan2(.555,r0)
 # Carry the image of the emerging B through the shot, then lead into A.
 relative=(k-cut)/60
 fly=2.84-relative*5.38/5.4
 aim=fly+.15*span(t,.07,.93)*(1-span(t,.93,2.45))
 follow=atan2(x-aim,z)
 dip=atan2(y-.084,np.hypot(x-aim,z))
 depart=span(t,5.53,8.49)
 forward=atan2(x+2.54,z)
 level=atan2(y,np.hypot(x+2.54,z))
 adjust=.28*span(t,6.2,8.55)+.695*span(t,7.82,11.40)
 toward=forward+adjust*(pi/2-forward)
 endpitch=level*(1-adjust)
 heading+=(follow-heading)*look
 tilt+=(dip-tilt)*look
 heading+=(toward-heading)*depart
 tilt+=(endpitch-tilt)*depart
 # Lens values are horizontal. Interpolate the image magnification in log space.
 lens=lambda f:math.log(tan(f*pi/360))
 mag=lens(wide(k))
 for start,end,value in [(-.46,.73,26.7),(1.4,3.60,26.),(3.55,7.36,81.),(8.05,12.16,60.)]:
  mag+=(lens(value)-mag)*span(t,start,end)
 fov=360/pi*atan(exp(mag))
 return view(k,p,heading,tilt,fov)
def take(blur=False):
 old=json.loads(Path('../chapter-eight-midpoint/take.json').read_text('utf8'))
 frames=old[:469]+[frame(k) for k in range(469,N)]
 if blur:
  for k in range(469,N):
   half=.15*(1-span(k,1180,1300))
   if half>.001:
    frames[k]['samples']=[frame(k+u) for u in [-half,0,half]]
 Path('take.json').write_text(json.dumps(frames,separators=(',',':')),'utf8')
 for name,k in [('handoff',579),('next',N-1)]:
  nxt={**base,'camera':frames[k]['camera'],'settings':{**base['settings'],'fov':frames[k]['fov']}}
  Path(name+'.json').write_text(json.dumps(nxt,ensure_ascii=False,indent=1),'utf8')
 return frames
keys=[469,514,548,568,579,589,600,612,624,640,660,680,710,741,762,790,835,880,904,940,970,996,1020,1048,1079,1110,1160,1200,1250,1315,1380,1408]
if __name__=='__main__':
 name=sys.argv[1]
 take()
 job(name,keys,864)
 for j in range(180):
  if Path('frames/'+name+'/1408.png').exists():break
  time.sleep(.1)
 sheet(name,keys,352,4)
