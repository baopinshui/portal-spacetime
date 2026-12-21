from pathlib import Path
d=Path(__file__).parent
def edit(file,repls):
    path=d/file
    s=path.read_text('utf8')
    for a,b in repls:
        assert s.count(a)==1,(file,a)
        s=s.replace(a,b)
    path.write_text(s,encoding='utf8')
edit('trajectory.py',[('R0=7.62','R0=7.12'),('rate*=1.0-.14','rate*=1.0-.080'),('def normal(x):return x/np.linalg.norm(x)\ndef angle(p):return atan2(p[1],p[0])\ndef diff(x,y):return atan2(sin(x-y),cos(x-y))\n','')])
edit('flight.py',[('R0=7.12\n',''),('Quintic Bezier with an end tangent matching the first free chord.','Smooth swing with an end tangent matching the first free chord.'),
    ('    z=mix(half,h,smooth(k,22,release))-(up*(release-22)/60)*np.clip((k-22)/(release-22),0,1)**3*(1-np.clip((k-22)/(release-22),0,1))*(4-3*np.clip((k-22)/(release-22),0,1))','    b=np.clip((k-22)/(release-22),0,1)\n    z=mix(half,h,smooth(b))-(up*(release-22)/60)*b**3*(1-b)*(4-3*b)'),
    ('1.02*smooth(k,57,105)-1.18*smooth(k,105,153)+1.14*smooth(k,153,198)-.73*smooth(k,215,322)','1.00*smooth(k,57,105)-.65*smooth(k,105,153)+.66*smooth(k,153,198)-.76*smooth(k,215,322)'),
    ('def curve(k,v,sm=0):','def curve(k,v):'),
    ('[0,21,32,43,57,73,88,110,140,170,195,227,270,305,337]','[0,21,32,43,56,68,87,110,140,170,195,227,270,305,337]'),
    ('-10,-7,-1,22,36,26,-1,-53,-96,-134,-194,-276,-338,-365','-10,-4,10,29.8,37,26,1,-51,-94,-132,-191,-272,-336,-365'),
    ('-10,-9,-.7,6.2,3.,-10.,-26,-25,-28,-39,-36,-28.63','-10,-9,-2.6,4.4,2.4,-10.,-23,-24,-28,-39,-36,-28.63')])
edit('finish.py',[("tag='第八节_左甩椅子与顺时针绕行'","tag='第八节_左甩椅子与顺时针绕行_频移'"),("(64,'频移：关'),",""),("        plate=bg.copy()","""        plate=bg.copy()
        transition=min(1,max(0,(35-k)/15))
        frequency=tuple(round(255+transition*(a-255)) for a in orange)
        plate.alpha_composite(line_image('频移：开',frequency),(0,64))""")])