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
