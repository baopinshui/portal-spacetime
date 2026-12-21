from record import d,ff,sp
import sys
name=sys.argv[1] if len(sys.argv)>1 else 'level3'
sp.run([ff,'-hide_banner','-loglevel','error','-y','-i',d/(name+'.mp4'),'-vf',r"select=not(mod(n\,30)),crop=1200:676:20:98,scale=224:126,tile=8x8:padding=1",'-frames:v','1','-update','1',d/(name+'.jpg')],check=True)