"""Extract the continuous rotating-door shot from the project's recording of
optozorax, What happens if you put a portal in a portal?, at about 21:25.
Retain the reference framing and retime the original movement to the caption."""
from functools import lru_cache
import subprocess
import cv2
import numpy as np
from PIL import Image


class PortalExcerpt:
    def __init__(self, recording, ff, duration):
        self.duration=duration
        width,height=1288,724
        filters=('trim=start_frame=242:end_frame=396,crop=1288:724:226:196,'
                 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24')
        cmd=[ff,'-v','error','-i',recording,'-an','-vf',filters,'-fps_mode','passthrough',
             '-f','rawvideo','-pix_fmt','rgb24','pipe:1']
        self.images=[]
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as dec:
            for _ in range(396-242):
                pixels=dec.stdout.read(width*height*3)
                if len(pixels)!=width*height*3:raise ValueError('Source shot ended early')
                frame=np.frombuffer(pixels,np.uint8).reshape(height,width,3)
                # The desktop recording duplicates the original 30 Hz frames.
                roi=frame[94:669:2,264:1124:2]
                if not self.images or cv2.absdiff(roi,last).mean()>.45:
                    self.images.append(frame)
                    last=roi
            if dec.wait():raise RuntimeError('Could not decode the optozorax excerpt')
        assert 72<=len(self.images)<=80
        self.grid=np.dstack(np.meshgrid(np.arange(width,dtype=np.float32),np.arange(height,dtype=np.float32)))
        self.flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)

    @lru_cache(maxsize=1)
    def motion(self,i):
        a,b=[cv2.cvtColor(cv2.resize(f,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2GRAY)
             for f in self.images[i:i+2]]
        return [cv2.resize(self.flow.calc(left,right,None),None,fx=2,fy=2)*2 for left,right in [(a,b),(b,a)]]

    def frame(self,k):
        time=k*(len(self.images)-1)/(self.duration-1)
        i=int(time);f=time-i
        a=self.images[i]
        if f<1.e-6:return Image.fromarray(a)
        ab,ba=self.motion(i)
        left=cv2.remap(a,self.grid+f*ba,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        right=cv2.remap(self.images[i+1],self.grid+(1-f)*ab,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        return Image.fromarray(cv2.addWeighted(left,1-f,right,f,0))
