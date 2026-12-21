from check import *
from preview import make
if __name__=='__main__':
 start=time.monotonic()
 while not staged(6).exists():
  if 'master error' in Path('render.log').read_text('utf8') or time.monotonic()-start>900:raise RuntimeError('check render')
  time.sleep(2)
 verifyFrames()
 make()
