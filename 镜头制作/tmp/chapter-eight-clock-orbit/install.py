from make import *
import shutil,re
from audit import audit,Z,HALF
samples=[-1,0,20,134,302,437,520,545,560,561,562,563,575,580,581,590,600,611,620,630,640,650,660,663]
def pack():
    audit(Z,HALF)
    proof(video,total,(1920,1080))
    log=json.loads((w/'orbit.json').read_text())
    f=log['frames']
    theta=np.array([row[1] for row in f])
    assert len(theta)==total and np.all(np.diff(theta[488:])>0)
    assert np.max(abs(np.diff(theta[561:])*60-np.radians(5.5)))<1e-9
    print('yaw change',np.degrees(theta[-1]-theta[0]),'max error',max(row[3] for row in f))
    sp.run([ff,'-v','error','-xerror','-i',video,'-f','null','-'],check=True)
    dest=media/name
    if not dest.exists():shutil.copy2(video,dest)
    assert dest.read_bytes()==video.read_bytes()
    (w/'edits.json').write_text(json.dumps([[start,end,bg,name]],ensure_ascii=False),'utf8')
    s=(w.parent/'chapter-six-desk-overhead/relink.jsx').read_text('utf-8-sig').replace('chapter-six-desk-overhead',w.name)
    s=s.replace('if(backup.exists)',"""var fgTrack=s.videoTracks[1].clips,found=false;
 for(var h=0;h<fgTrack.numItems;h++){var c=fgTrack[h];if(c.start.ticks/T===130033&&c.end.ticks/T===130614&&c.projectItem.getMediaPath()===File(base+'"""+fg+"""').fsName)found=true;}
 if(!found)throw Error('前景有变化');
 if(backup.exists)""")
    s=s.replace("if(it.getMediaPath()!==item[2].fsName", "if(it.isOffline()||it.getMediaPath()!==item[2].fsName")
    (w/'relink.jsx').write_text(s,'utf-8-sig')
    s=(last/'check.jsx').read_text('utf-8-sig').replace(last.name,w.name)
    s=re.sub(r'var samples=\[.*?\]', 'var samples='+str([start+k for k in samples]),s)
    (w/'check.jsx').write_text(s,'utf-8-sig')
if __name__=='__main__':pack()
