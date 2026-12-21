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
 new=still(target(0,True),0,True)
 print('overlay difference',np.mean(cv.absdiff(tags,new)),np.max(cv.absdiff(tags,new)))
 assert np.array_equal(new,tags)
def checkAlpha():
 for i in range(7):
  k=cuts[i]+(cuts[i+1]-cuts[i])//2
  tag=still(target(i,True),k-cuts[i],True)
  assert tag[:640,:384].tobytes()==upper(k)
  assert not tag[:,384:,3].any() and not tag[640:,:,3].any()
 print('7 transparent layers OK')
def verifyFrames():
 totals=[]
 for i in range(3):
  a,b=cuts[i:i+2]
  p=staged(i)
  for k in [a,(a+b)//2,b-1]:
   y=still(p,k-a); ref=np.asarray(Image.open(source/f'{k:04d}.png'))[:,:,:3]
   diff=cv.absdiff(y,ref).mean()
   assert diff<4,(i,k,diff)
   totals.append(diff)
 print('3 clips start, midpoint, last vs rendered mean',np.mean(totals),'max per frame',max(totals))

def check_take():
 previous=json.loads((here.parent/'chapter-eight-clock-test/take.json').read_text('utf8'))
 take=json.loads((here/'take.json').read_text('utf8'))
 assert take['base']==previous['base']
 assert take['frames'][0]['camera']==previous['frames'][0]['camera']
 assert take['frames'][0]['background']==0 and take['frames'][240]['background']==1
 assert all(take['frames'][k]['background']<=take['frames'][k+1]['background'] for k in range(240))
 assert all(old['fade']==new['fade'] and old['camera']['state']['chart']==new['camera']['state']['chart'] and old['camera']['coordinateTime']==new['camera']['coordinateTime'] for new,old in zip(take['frames'],previous['frames']))
 for a,b in [(410,879),(1120,2088)]:
  assert all(np.array_equal(seq.pose(k)[0]['q'],seq.pose(a)[0]['q']) for k in range(a,b))
 assert np.allclose(seq.mb@(seq.small-seq.ob),[0,0,seq.zf])
 assert np.allclose(seq.ma@(seq.cube['position']-seq.oa),[0,0,seq.z0])
 for k,expected in [(250,(1,1,1)),(565,(1,.5,2)),(1120,(.5,1,1))]:assert np.allclose(vals(k),expected)
 print('Original rear set, opening, time, chart and clock scale confirmed. Both closeups are stationary, both centers on normal.')
def check_blend():
 def pix(k):return cv.imread(str(source/f'{k:04d}.png'))[508:593,1462:1610,:].astype(float)
 clean,end=pix(0),pix(240)
 v=end-clean
 mask=np.abs(v)>24
 assert mask.sum()>200,mask.sum()
 ratios=[]
 for k in range(0,241,30):
  a=np.median((pix(k)-clean)[mask]/v[mask]); ratios.append(round(float(a),3))
  assert abs(a-seq.ease(k,0,240))<.04,(k,a)
 print('B rear image, measured progression:',ratios)
if __name__=='__main__':
 for op in sys.argv[1:]:
  if op=='still':check_take();check_blend();match();checkAlpha()
  if op=='finish':verifyFrames()
