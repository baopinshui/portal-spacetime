import sys,json,time
from pathlib import Path
from PIL import Image
tmp=Path(Path('scratch.txt').read_text())
def job(name,frames,w=864,ss=1):
 assert not Path('job.json').exists() and not Path(name+'.job').exists()
 Path('send.tmp').write_text(json.dumps(dict(id=name,frames=list(frames),w=w,ss=ss)),'utf8')
 Path('send.tmp').rename('job.json')
def sheet(name,frames,w=512,cols=3):
 h=w*9//16
 board=Image.new('RGB',(w*cols,h*((len(frames)+cols-1)//cols)))
 for j,k in enumerate(frames):
  f=tmp/name/('%04d.png'%k)
  with Image.open(f) as im:board.paste(im.resize((w,h)),(w*(j%cols),h*(j//cols)))
 board.save(name+'.jpg',quality=95)
if __name__=='__main__':
 name=sys.argv[1]
 keys=[0,16,31,35,39,47,58,70,81,96,110,123,142,166,199]
 job(name,keys,864)
 for t in range(75):
  if (tmp/name/'0199.png').exists():break
  if name+' error' in Path('render.log').read_text('utf8'):raise RuntimeError('see render.log')
  time.sleep(.2)
 sheet(name,keys,448)
