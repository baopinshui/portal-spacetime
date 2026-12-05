from pathlib import Path
import base64,struct
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
s=Path('tmp/editorial1129/read_caps.py').read_text('utf-8-sig')
exec(s[s.index('def dec'):s.index('caps=')])
for a,b,body in get(scancap.p):
 i,j=int(a)//4233600000,int(b)//4233600000
 if 26600<=i<=28100:print(i,j,dec(base64.b64decode(body)))
