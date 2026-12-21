from finish import *
from time import sleep,time
f=read
def ready(d,k):
    file=here/d/f'{k:03d}.png'
    t=time()
    while not file.is_file():
        if time()-t>120:raise TimeoutError(file)
        sleep(.35)
    return f(d,k)
import finish
finish.read=ready
mediafile(False)
