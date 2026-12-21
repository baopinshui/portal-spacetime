from recap import *

# Read the actual edit in sequence time. Every small screen addresses its own
# source time on this strip and advances at the original playback rate.
origin=4000
stride=4
chunk=1000
size=(160,90)
length=(122740-origin)//stride
def path(i):return w/'cache'/f'archive-{i:02}.raw'
def chunk_job(i):
    n=min(chunk,length-i*chunk);p=path(i)
    if not (i==1 and '--rate-fix' in sys.argv) and p.exists() and p.stat().st_size==n*size[0]*size[1]*3:return
    arr=np.memmap(p.with_suffix('.part'),np.uint8,'w+',shape=(n,size[1],size[0],3))
    fill_program(arr,origin+i*chunk*stride,stride,size,allow_gaps=True)
    arr.flush();del arr;os.replace(p.with_suffix('.part'),p)
class Archive:
    def __init__(self):
        self.banks=[np.memmap(path(i),np.uint8,'r',shape=(min(chunk,length-i*chunk),size[1],size[0],3))
                    for i in range((length+chunk-1)//chunk)]
    def frame(self,start_frame,k):
        index=(start_frame+k-origin)//stride
        return self.banks[index//chunk][index%chunk]
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        for i,_ in enumerate(pool.map(chunk_job,range((length+chunk-1)//chunk))):print(i,flush=True)
