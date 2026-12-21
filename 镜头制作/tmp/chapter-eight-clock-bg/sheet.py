from plan import *
from PIL import Image
def show(folder,frames=None,w=640,name='layout.jpg'):
 files=sorted((tmp/folder).glob('*.png')) if frames is None else [tmp/folder/('%04d.png'%k)for k in frames]
 h=w*9//16
 board=Image.new('RGB',(w*2,h*((len(files)+1)//2)))
 for j,f in enumerate(files):
  with Image.open(f) as im:board.paste(im.resize((w,h)),(w*(j%2),h*(j//2)))
 board.save(name,quality=95)
if __name__=='__main__':show(sys.argv[1])
