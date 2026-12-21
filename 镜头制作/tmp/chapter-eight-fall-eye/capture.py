from fall import *
def run():
    cam=Camera(2)
    clock=time.monotonic()
    with (work/'audit.csv').open('a',newline='') as f:
        log=csv.writer(f)
        for k in range(duration):
            path=raw/f'{k}.rgb'
            if path.exists():continue
            if split<k<184:
                # Short virtual shutter for the 180 degree nod; the free fall itself
                # samples single, equally spaced values of proper time.
                samples=[cam.image(k,s) for s in (-.162,-.054,.054,.162)]
                pixels=cv2.addWeighted(cv2.addWeighted(samples[0][0],.5,samples[1][0],.5,0),.5,cv2.addWeighted(samples[2][0],.5,samples[3][0],.5,0),.5,0)
                metrics=np.array([v for _,v in samples])
                data=list(metrics.max(0));data[-2]=metrics[:,-2].min()
            else:pixels,data=cam.image(k)
            if k in [0,193]:
                ref=np.fromfile(prev/'raw'/('415-0.rgb' if k==0 else '165-0.rgb'),np.uint8).reshape(1080,960,3)
                diff=cv2.absdiff(ref,pixels[:,-960:])
                print('match previous',k,diff.mean(),diff.max(),flush=True)
                assert diff.mean()<1
            pixels.tofile(path.with_suffix('.part'));path.with_suffix('.part').rename(path)
            log.writerow([k,*data])
            if k%20==0 or k==449:print(k,round(time.monotonic()-clock,2),np.round(data,6),flush=True);f.flush()
if __name__=='__main__':run()
