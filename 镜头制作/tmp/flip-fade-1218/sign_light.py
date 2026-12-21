from batch import *
import struct,os
sys.path.insert(0,str(w.parent/'chapter-nine-clock-recall'))
import recall
work=w/'sign-light'
work.mkdir(exist_ok=True)
def basis(j):
    p=stage/f'shot{j}'/('scene.html' if j!=427 else 'master.html')
    s=p.read_text('utf8')
    data=s[s.rindex('(()=>{window.beginCompound='):]
    return json.JSONDecoder().raw_decode(data[data.index('={"cfg"')+1:])[0]['cfg']['mouths'][0]['basis']
def align_light(html,ref):
    # The co-moving key light is stored in material coordinates. A's worldline
    # was re-anchored for the acceleration shot. Give its attached plaque the
    # same material light across the continuous shot, independently of the pose.
    needle='...(label?{basis:m.basis}:{})'
    assert html.count(needle)==1
    return html.replace(needle,'...(label?{basis:i===0?'+json.dumps(ref)+':m.basis}:{})')
def build():
    base=stage/'shot422'
    html=(base/'scene.html').read_text('utf8')
    ref=basis(423)
    assert all(basis(i)==ref for i in (424,425,426))
    (work/'scene.html').write_text(align_light(html,ref),'utf8')
    js=(base/'run.cjs').read_text('utf8').split(' const args=')[0]
    js+=r"""
 const t=Date.now();
 for(const [first,last] of [[2973,3290],[2545,2973]]) {
  if(!process.argv.includes(String(first)))continue;
  for(let k=first;k<last;k++){
    const buf=Buffer.from(await ev('compoundFrame('+k+')'),'base64');
    if((k-first)%60===0||[2956,2970,2971,2972,2974,3287,3288,3289].includes(k)){
     const file=path.join(out,'sample'+k);
     fs.writeFileSync(file+'.png',buf);
     fs.writeFileSync(file+'-status.png',Buffer.from(await ev('compoundFrame('+k+',5)'),'base64'));
    }
    const header=Buffer.alloc(8);header.writeUInt32LE(k,0);header.writeUInt32LE(buf.length,4);
    process.stdout.write(header);
    if(!process.stdout.write(buf))await once(process.stdout,'drain');
  }
 }
 ws.close();
 }finally{chrome.kill();enc?.kill()}
 })().catch(e=>{console.error(e);process.exit(1)});"""
    (work/'run.cjs').write_text(js,'utf8')
def render():
    build()
    tasks=[(j,start,end) for j,start,end in [(422,2973,3290),(421,2545,2973)] if not (work/f'{j}.mp4').exists()]
    if not tasks:return
    space()
    st=time.monotonic()
    with sp.Popen(['node','run.cjs','proof','--yaw=-52',*[str(v[1]) for v in tasks]],cwd=work,stdout=sp.PIPE) as node:
      try:
        for j,start,end in tasks:
            part=work/f'{j}.part.mp4'
            with sp.Popen(encoder(part,'png' if j==422 else 'bgr24',11 if j==422 else 10),stdin=sp.PIPE) as enc:
                try:
                    if j==421:
                        assert recall.N==451 and recall.cut==160260
                        for k in range(23):enc.stdin.write(recall.plate(k,None).data)
                    for i in range(start,end):
                        record=node.stdout.read(8)
                        assert len(record)==8,record
                        k,n=struct.unpack('<II',record)
                        assert k==i and n<12_000_000,(k,i,n)
                        buf=node.stdout.read(n)
                        assert len(buf)==n
                        if j==422:enc.stdin.write(buf)
                        else:enc.stdin.write(recall.plate(k-2522,cv2.imdecode(np.frombuffer(buf,'u1'),cv2.IMREAD_COLOR)).data)
                        if i%40==0 or i in [start,end-1]:print(j,i-start+1,end-start,round(time.monotonic()-st,1),flush=True)
                finally:enc.stdin.close()
                assert enc.wait()==0
            verify(part,rows[j][2]-rows[j][1]);part.rename(work/f'{j}.mp4')
      finally:node.stdout.close()
      assert node.wait()==0
if __name__=='__main__':render()
