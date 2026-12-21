from deliver import *
def still(p,k,alpha=False):
 fmt='rgba' if alpha else 'rgb24'
 args=ffargs()+['-ss',str(k/60.),'-i',p,'-an','-frames:v','1']
 if not alpha:args+=['-vf','scale=in_color_matrix=bt709:out_range=pc']
 raw=sp.check_output(args+['-pix_fmt',fmt,'-f','rawvideo','-'])
 return np.frombuffer(raw,np.uint8).reshape(1080,1920,4 if alpha else 3)
def show(lst,out='stage.jpg',n=2,w=672):
 h=w*9//16
 board=Image.new('RGB',(w*n,(h+22)*((len(lst)+n-1)//n)))
 from PIL import ImageDraw
 pen=ImageDraw.Draw(board)
 for j,k in enumerate(lst):
  im=Image.open(source/('%04d.png'%k)).convert('RGBA')
  ob=Image.frombytes('RGBA',(384,640),upper(k))
  im.alpha_composite(ob)
  x=w*(j%n);y=(h+22)*(j//n);board.paste(im.resize((w,h)),(x,y))
  pen.text((x+5,y+h),'k=%04d  %s'%(k,' / '.join('%.3f'%f for f in vals(k))))
 board.save(out,quality=95)
def match():
 title='第八节_时空构造结论_双门停留'
 prev=still(media/(title+'.mp4'),225)
 tags=still(media/'逐帧无损'/(title+'_场景参数.mov'),225,True)
 actual=np.asarray(Image.open(source/'0000.png'))[:,:,:3]
 print('first frame vs hold',np.mean(cv.absdiff(prev,actual)),np.percentile(cv.absdiff(prev,actual),99.9))
 new=still(staged(0,True),0,True)
 print('overlay difference',np.mean(cv.absdiff(tags,new)),np.max(cv.absdiff(tags,new)))
 assert np.array_equal(new,tags)
def checkAlpha():
 for i in range(7):
  k=cuts[i]+(cuts[i+1]-cuts[i])//2
  tag=still(staged(i,True),k-cuts[i],True)
  assert tag[:640,:384].tobytes()==upper(k)
  assert not tag[:,384:,3].any() and not tag[640:,:,3].any()
 print('7 transparent layers OK')
def verifyFrames():
 totals=[]
 for i in range(7):
  a,b=cuts[i:i+2]
  p=staged(i)
  for k in [a,(a+b)//2,b-1]:
   y=still(p,k-a); ref=np.asarray(Image.open(source/f'{k:04d}.png'))[:,:,:3]
   diff=cv.absdiff(y,ref).mean()
   assert diff<4,(i,k,diff)
   totals.append(diff)
 print('all 7 start, midpoint, last vs rendered mean',np.mean(totals),'max per frame',max(totals))
def checkPath():
 assert np.allclose(seq.pose(0)[0]['q'],seq.pos0)
 assert np.allclose(seq.frame(0)['camera']['forward'],seq.prior['camera']['forward'])
 assert abs(seq.aim(0)[1]-84.4)<1e-7
 for a,b in [(0,878),(1120,2088)]:
  assert all(np.linalg.norm(np.array(seq.pose(k)[0]['q'])-seq.pose(a)[0]['q'])<1e-9 for k in range(a,b))
 # Sweep the support of every transverse corner across the finite-thickness disk.
 radii=[np.hypot(abs(seq.u+z*seq.du)+seq.h,abs(seq.v+z*seq.dv)+seq.h) for z in [-seq.a-seq.h,seq.h+seq.a]]
 assert max(radii)<2
 assert abs(seq.unit(1054)-.5)<1e-8
 assert np.max(np.abs(np.array(seq.pose(1121)[0]['q'])-seq.stop))<1e-9
 for k,expected in [(70,(1,1,1)),(565,(1,.5,2)),(1060,(.5,1,1))]:assert np.allclose(vals(k),expected)
 print('transverse extent',max(radii),'m, entrance radius 2; camera chart 1 frames',seq.ka,seq.kb)
if __name__=='__main__':
 for arg in sys.argv[1:]:
  if arg=='start':match();checkPath()
  elif arg=='labels':checkAlpha()
  elif arg=='finish':verifyFrames()
  else: show(list(map(int,arg.split(','))))

