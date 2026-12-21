from batch import *
src=root/'examples/weyl-flight'
target=w.parent/'spectral-1218-flight'
ext=json.loads((w/'extlist.json').read_text('utf8'))
ids=[i for i,(name,k,pix) in enumerate(ext) if pix]
def item(i):return target/ext[i][0]
def check(i):
 f=item(i);n=int(sp.check_output([fp,'-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',src/f.name]).strip().strip(b','))
 verify(f,n)
def setup():
 for d in src.iterdir():
    if not d.is_dir():continue
    to=target/d.name;to.mkdir(parents=True,exist_ok=True)
    for p in d.iterdir():
        if p.suffix not in ['.glsl','.frag','.js','.cjs','.py','.htm']:continue
        s=p.read_text('utf8')
        if p.suffix=='.cjs':
           s=s.replace("headless:false","headless:true").replace("'--use-angle=vulkan'","'--use-angle=vulkan','--enable-gpu'").replace('timeout:120000','timeout:240000')
           s=s.replace("channel:'msedge'","channel:'chrome'")
        (to/p.name).write_text(s,'utf8')
 for d,path,argv in [('src','build.py',['gpu']),('grow','build_growth.py',[]),('symmetric','build_symmetric.py',[])]:
    html=sp.check_output(['python','-B',path,*argv],cwd=target/d).decode('utf8')
    assert 'uFadePerOctave' in html and 'mix(spectral,hue' not in html
    print(d,len(html),html.count('uFadePerOctave'))
def run():
 jobs=[('src','render',[0,9],[]),('grow','run',[11,12],[]),('symmetric','run',[3,4],[]),('symmetric','run',[5],['tail']),('symmetric','join',[5,6],[]),('onesided','render',[1,2],[]),('inverse','run',[10],[])]
 for d,tool,ix,args in jobs:
    if len(sys.argv)>1 and d not in sys.argv:continue
    try:
        if all(item(i).is_file() for i in ix):
            try:
                for i in ix:check(i)
                continue
            except Exception:pass
        print('RENDER',d,ix,time.ctime(),flush=True);space()
        if tool=='join':cmd=['python','-B','join.py']
        else:cmd=['node',tool+'.cjs','movie',*args]
        sp.run(cmd,check=True,cwd=target/d,timeout=3600)
        if args==['tail']:verify(target/'symmetric/retreat.mp4',600)
        else:
            for i in ix:check(i)
        print('FINISHED',d,ix,time.ctime(),flush=True)
    except Exception:traceback.print_exc()
if __name__=='__main__':setup();run()
