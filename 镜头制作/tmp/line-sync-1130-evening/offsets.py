from read_caps import *
T=4233600000
a=sorted(a,key=lambda x:int(x[0]))
old=sorted(get(B/'tmp/line-sync-1130/传送门.prproj'),key=lambda x:int(x[0]))
print('later offsets',Counter((int(x[0])-int(y[0]))//T for x,y in zip(a[148:],old[149:])))
print('gaps',[(i,(int(x[0])-int(a[i-1][1]))//T) for i,x in enumerate(a) if i>0 and x[0]!=a[i-1][1]][:30])
print('length',int(a[-1][1])//T,[(width(caps[i]),width(lines[i+1])) for i in [148,149]])
