from finish import *
def frames(path,count):
 args=[ff,'-v','error','-xerror','-i',path,'-frames:v',str(count),'-vf','scale=480:270:in_color_matrix=bt709:out_range=pc:flags=area,format=bgr24','-f','rawvideo','-']
 return np.frombuffer(sp.check_output(args),np.uint8).reshape(count,270,480,3)
old=frames(original,101)
new=frames(pic,132)
d=np.abs(new[:101].astype(float)-old).mean((1,2,3))
a=[cv.absdiff(cv.resize(base(k),(480,270),interpolation=cv.INTER_AREA),new[k]).mean() for k in range(101,132)]
print('mean abs error maxima, approved intro and new render',max(d),max(a))
assert max(d)<2. and max(a)<4.
print('transition luma variation',np.abs(np.diff(new[99:].astype(float),axis=0)).mean((1,2,3)).round(2))
