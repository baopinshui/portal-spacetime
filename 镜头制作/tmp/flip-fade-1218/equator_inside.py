from batch import *
dest=w/'equator'
def mod(m):
 s=m[0]
 if 'float inspection=' not in s:return s
 i=s.index('float inspection=')
 j=s.index('void main(',i)
 k=s.index('void pgMotionTransit(')
 h=s[i:j]+'int ptCount=0;\n'
 s=s[:k]+h+s[k:i]+s[j:]
 s=s.replace('Z=next;p=momentum;distance+=h*thickness*affineWeight;count++;','''Z=next;p=momentum;distance+=h*thickness*affineWeight;count++;
 {vec4 coord=pgUnitDecode(chart,Z);probeEvt(96+ptCount,vec4(coord.x,chart==3?-2.-.19098593171*(coord.z+HALFPI):coord.y,chart==3?coord.y:coord.w,float(chart)));ptCount++;}''')
 s=s.replace('probeEvt(94,vec4(rayTime,q));','probeEvt(94,vec4(float(ptCount),q));')
 s=s.replace('if(gl_FragCoord.y>=384.)','if(gl_FragCoord.y>=1076.||gl_FragCoord.x<1438.||gl_FragCoord.x>1552.)')
 return s
s=re.sub(r'<script id="[^"]+" [^>]+>.*?</script>',mod,(dest/'scene.html').read_text('utf8'),flags=re.S)
s=s.replace('settings.step=.008;settings.budget=2400;', 'settings.step=.00001;settings.budget=2400;')
(dest/'inside.html').write_text(s,'utf8')
js=(dest/'run.cjs').read_text('utf8').replace("'scene.html'","'inside.html'").replace("['ray','plain','check']","['check']").replace("key+'.png'","'inside.png'")
(dest/'inside.cjs').write_text(js,'utf8')
sp.run(['node','inside.cjs','proof','--yaw=-52'],cwd=dest,timeout=160,check=True)
