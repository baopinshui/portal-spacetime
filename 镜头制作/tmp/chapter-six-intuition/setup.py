from pathlib import Path
from encode import w,start,cuts
import json
s=(w.parent/'chapter-five-matched-motion/install.jsx').read_text('utf8').replace('chapter-five-matched-motion',w.name)
s=s.replace('第五节_非惯性双门升格续至物理图像句末','第五节_从桌面返回非惯性门')
s=s.replace('a===74529&&b===74965','a===77518&&b===77821').replace('a<77821&&b>74965','a<78874&&b>77821')
s=s.replace('||backup.exists','||!backup.exists').replace("save();if(!project.copy(backup.fsName))throw Error('备份失败');","")
a=s.index('var edits=');b=s.index(';',a)
edits=[[a+start,b+start,n+'.mp4'] for a,b,n in cuts]
s=s[:a]+'var edits='+json.dumps(edits,ensure_ascii=False)+s[b:]
s=s.replace('s.setPlayerPosition(pos);save();\n    }catch','s.setPlayerPosition(String(77821*T));save();\n    }catch')
(w/'install.jsx').write_text(s,'utf8')
p=(w.parent/'chapter-five-vertical-hinges/proof.jsx').read_text('utf8').replace('chapter-five-vertical-hinges',w.name)
frames=[-1,0,45,112,136,155,156,185,215,216,245,345,392,393,775,776,940,1052]
a=p.index('var frames=');b=p.index(';',a)
(w/'proof.jsx').write_text(p[:a]+'var frames='+str([start+v for v in frames])+p[b:],'utf8')
