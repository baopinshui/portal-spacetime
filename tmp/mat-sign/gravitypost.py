from post import *
for n in (12,13,14,15,16):
 marker={12:'pacing-0353-orbit-render.cjs',13:'pacing-0353-observers-render.cjs',14:'stress21-render.cjs',15:'paper-collapse-render.cjs',16:'paper-collapse-tail.cjs'}[n]
 waitfile(B/(marker+'.ok'))
 if n>=14:finish(n)
 audit(n)
