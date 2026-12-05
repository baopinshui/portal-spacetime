import time
from pathlib import Path
from PIL import Image
import numpy as np
w=Path('C:/Users/bcy00/AppData/Local/Temp/portal-title-restore-20261203');ref=Path('C:/Users/bcy00/AppData/Local/Temp/portal-title-position-20261203')
for n in (3176,3245,3261,3277):
    path=w/f'pr-{n}.png'
    for attempt in range(50):
        try:
            actual=np.array(Image.open(path).convert('RGB'))
            break
        except OSError: time.sleep(.2)
    else: raise RuntimeError(path)
    original=np.array(Image.open(ref/f'after-{n}.png').convert('RGB'))
    delta=np.abs(actual.astype(np.int16)-original)
    assert np.mean(delta)<.1,(n,np.mean(delta))
    print('match', n, delta.max(), round(float(delta.mean()),4))

