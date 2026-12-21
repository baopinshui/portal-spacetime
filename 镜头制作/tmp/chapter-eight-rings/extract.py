from pathlib import Path
import sys, os
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'chapter-eight-title'))
import archive as a
import recap
a.size=(80,45)
a.stride=3
a.length=(122740-a.origin)//a.stride
a.chunk=2000
(here/'bank').mkdir(exist_ok=True)
a.path=lambda i:here/'bank'/f'footage-{i:02}.raw'
if __name__=='__main__':
    with a.ThreadPoolExecutor(3) as pool:
        for j in pool.map(a.chunk_job,range((a.length+a.chunk-1)//a.chunk)):
            print('ready',flush=True)
