from render import *
import csv
folder=w/'camera'
def run():
    folder.mkdir(exist_ok=True)
    renderer=Renderer(2)
    timer=time.monotonic()
    with (folder/'audit.csv').open('a',newline='') as data:
        log=csv.writer(data)
        for k in range(count):
            p=folder/f'{k}.rgb'
            if p.exists() and p.stat().st_size==width(k)*1080*3:continue
            pic,stats=renderer.picture(k)
            pic.tofile(p)
            log.writerow([k,width(k),timing(k),camera(k)[0],*stats])
            if k%30==0 or k==count-1:
                print(k,round(time.monotonic()-timer,2),stats,flush=True)
                data.flush()
if __name__=='__main__':run()
