from pathlib import Path
import json,re
p=Path(__file__).resolve().parent
old=p.parent/'chapter-five-comoving-charts'
root=p.parents[1]
html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
anchor='syncParameters();syncCameraUI();initialize();'
assert html.count(anchor)==1
(p/'scene.html').write_text(html.replace(anchor,(p/'shot.js').read_text('utf8')+'\n'+anchor),'utf8')
ground=json.loads((p.parent/'chapter-five-orbit/delivery/audit.json').read_text('utf8'))['landing']['scene']['objects']
ground=next(g for g in ground if g['id']=='ground')
run=(old/'render.cjs').read_text('utf8')
lead=run.replace("const dir=__dirname,out=path.join(dir,'delivery')","const dir=path.resolve(__dirname,'../chapter-five-comoving-charts'),out=path.join(__dirname,'lead-in')")
lead=lead.replace('length:1216},(_,i)=>i','length:18},(_,i)=>1216+i')
(p/'render-lead.cjs').write_text(lead,'utf8')
a=run.index("await send('Page.navigate'");b=run.index('const option=',a)
run=run[:a]+'''await send('Page.navigate',{url:pathToFileURL(file).href});
let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
console.log('Native ready',state.renderer);
const audit=await ev('beginGateShot('+JSON.stringify(GROUND)+')');
fs.writeFileSync(path.join(dir,'audit.json'),JSON.stringify(audit,null,2));
'''.replace('GROUND',json.dumps(ground,ensure_ascii=False))+run[b:]
run=run.replace('length:1216','length:2125').replace("'shotFrame('+i+')'","'gateShot('+i+')'")
run=run.replace('ws.close();',"fs.writeFileSync(path.join(dir,'poses.json'),JSON.stringify(await ev('window.gateSampledStates')));ws.close();")
(p/'render.cjs').write_text(run,'utf8')
cuts=[72404,72564,74529]
names=['第五节_俯视对齐双门乱码切换_38帧_A轴右移','第五节_双门俯视下降合镜与升格_20分17秒起升格']
edits=list(zip(cuts,cuts[1:],names))
enc=(old/'encode.py').read_text('utf8').replace('range(1216)','range(2125)')
enc=re.sub(r'^clips = .*$', 'clips = '+repr([(a-cuts[0],b-a,n) for a,b,n in edits]),enc,flags=re.M)
(p/'encode.py').write_text(enc.replace('clips[2:]', 'clips[1:]'),'utf8')
install=(old/'install.jsx').read_text('utf8').replace(old.name,p.name)
for a,b in [('第五节_抛开嵌入与双门持续运动','第五节_连接两端坐标系_贴合'),('a===70780&&b===71188','a===72113&&b===72404'),('a<72404&&b>71188','a<74529&&b>72404'),('pos/T>=71188&&pos/T<72404?pos:String(71188*T)','String(72404*T)')]:
    assert a in install
    install=install.replace(a,b)
install=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps([[a,b,n+'.mp4'] for a,b,n in edits],ensure_ascii=False)+';',install)
(p/'install.jsx').write_text(install,'utf8')
