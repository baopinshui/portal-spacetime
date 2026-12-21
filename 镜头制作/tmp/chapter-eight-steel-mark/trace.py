from steelmark import *
def instrument():
 s=forge().replace('float pgMotionPlane(', 'vec4 debug0,debug1,debug2,debug3;float pgMotionPlane(')
 s=s.replace('return f-F*D/(D*D-F*(A+f*(3.*B+6.*f*C)));','''float test=f-F*D/(D*D-F*(A+f*(3.*B+6.*f*C)));
 if(!(test>=0.&&test<=1.)){debug0=vec4(q,edge,h,test);debug1=vec4(v,A,B,C);}
 return test;''')
 s=s.replace('error=max(error,abs(speed-1.));','if(abs(speed-1.)>error){debug2=vec4(q,ds);debug3=vec4(v,speed);}error=max(error,abs(speed-1.));')
 return s.replace('stats=vec4(float(invalid),float(hops),error,1.);','stats=error>.0001?debug'+str(j)+':vec4(0.);')
stereo.shader=instrument
for j in range(4):
 cam=Scene(2)
 def get(n):
    data=np.frombuffer(cam.fbo.read(components=4,attachment=1,dtype='f4'),np.float32).reshape(2160,3840,4)
    y,x=np.nonzero(np.any(data!=0.,axis=-1));print(j,y[:3],x[:3],data[y[:3],x[:3]])
    return np.zeros((1080,1920,3),'u1'),[1,0,1,1]
 cam.get=get
 film(60,cam)
 del cam
