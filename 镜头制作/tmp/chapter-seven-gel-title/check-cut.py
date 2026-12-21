from pathlib import Path
import cv2, numpy as np
from PIL import Image,ImageDraw
w=Path(__file__).resolve().parent
def frame(k):
 p=w/'final'/f'f{k:04}.png'
 return np.asarray(Image.open(p).convert('RGB').resize((480,270),Image.Resampling.LANCZOS))
if __name__=='__main__':
 for a,b in [(0,1),(100,101),(191,192),(192,193),(205,206),(216,217),(317,318),(390,391)]:
    print(a,b,abs(frame(a).astype(float)-frame(b)).mean().round(1))
