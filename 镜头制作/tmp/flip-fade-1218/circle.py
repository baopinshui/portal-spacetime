from batch import *
folder=w/'circleB';folder.mkdir(exist_ok=True)
p=stage/'shot424'
def mod(m):
 s=m[0]
 if 'pgMotionTransit(rayScale,' not in s:return s
 i=s.rfind('void main(')
 a=s[i:]
 a=a.replace('int events=0,','uint logB=0u;int events=0,')
 a=a.replace('externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);','externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);logB=16u*logB+uint(3*hitMouth+chart);')
 a=a.replace('throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q[si]>0.?1:0);','logB=16u*logB+uint(q[si]>0.?8:7);throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q[si]>0.?1:0);')
 a=a.replace('rimToFace(chart,q,v,sign(q.y));','rimToFace(chart,q,v,sign(q.y));logB=16u*logB+uint(9+chart);')
 a=a.replace('faceToRim(chart,q,v);','logB=16u*logB+9u;faceToRim(chart,q,v);')
 a=a.replace('if(uDebug==10){','''if(uDebug==5){outColor=vec4(float((logB>>16u)&255u)/255.,float((logB>>8u)&255u)/255.,float(logB&255u)/255.,1.);return;}
 if(uDebug==4){outColor=vec4(float(nearestRow+1)/255.,float(events)/255.,.5+.04*(log2(sourceEnergy)+energyExponent),1.);return;}
 if(uDebug==3){outColor=vec4(.5+.5*v,1.);return;}
 if(uDebug==2){outColor=vec4(.5+.02*q,1.);return;}
 if(uDebug==10){''')
 return s[:i]+a
s=re.sub(r'<script id="[^"]+" [^>]+>.*?</script>',mod,(p/'scene.html').read_text('utf8'),flags=re.S)
(folder/'scene.html').write_text(s,'utf8')
js=(p/'run.cjs').read_text('utf8').split(' const args=')[0]+'''
for (const debug of [5,4,3,2,0]){fs.writeFileSync(path.join(out,'r'+debug+'.png'),Buffer.from(await ev('compoundFrame(501,'+debug+')'),'base64'));console.log(debug);}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});'''
(folder/'run.cjs').write_text(js,'utf8')
sp.run(['node','run.cjs','proof','--yaw=-52'],cwd=folder,check=True,timeout=150)
