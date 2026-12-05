from finish import *
def waitfile(p): 
 while not p.exists():time.sleep(4)
def waitjob(p,count):
 while True:
  if p.is_file() and p.stat().st_size>4096:
   # MP4 producer writes faststart metadata at finalization. Avoid noisy decode probes.
   with p.open('rb') as src:head=src.read(160)
   if b'moov' in head:
    c=cv2.VideoCapture(str(p));v=info(c);c.release()
    if v==(1920,1080,60,count):return
  time.sleep(5)
def pipeline():
 cv2.setNumThreads(2)
 for n,(a,b,t,orig) in enumerate(clips):
  if (B/f'qa{n}.json').exists():continue
  try:
   p=media(n);d=p.parent
   if n==6:waitfile(d/'f162.jpg');finish(n)
   elif n==7:finish(n)
   elif n==8:waitfile(d/'f601.jpg');finish(n)
   elif n in (9,10,11):waitfile(B/(d.name+'-render.cjs.ok'));finish(n)
   elif n==14:waitfile(B/'stress21-render.cjs.ok');finish(n)
   elif n in [15,16]:waitfile(B/('paper-collapse-render.cjs.ok' if n==15 else 'paper-collapse-tail.cjs.ok'));finish(n)
   elif n in [17,18]:waitfile(B/'chapter-two-render.cjs.ok');finish(n)
   c=cv2.VideoCapture(str(orig));L=info(c)[3];c.release()
   waitjob(p,L)
   audit(n)
  except Exception:traceback.print_exc();print('FAILED POST',n,flush=True)
if __name__=='__main__':pipeline()
