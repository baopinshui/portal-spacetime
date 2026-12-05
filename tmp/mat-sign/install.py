from audit import *
def destination(orig):return orig.parent/'绿板署名'/(orig.stem+'_绿板署名.mp4')
def stage():
 seq=[]
 for n,(a,b,t,orig) in enumerate(clips):
  stats=json.loads(read(B/f'qa{n}.json'));assert min(v[2] for v in stats)>.985 and max(v[1] for v in stats)<4,(n,stats)
  target=destination(orig);target.parent.mkdir(exist_ok=True)
  import filecmp
  if target.exists():assert filecmp.cmp(media(n),target,shallow=False)
  else:shutil.copy2(media(n),target)
  seq.append([orig.name,'绿板署名/'+target.name,a,b,t])
 s=read(O/'desk-halves/link.jsx')
 s=re.sub(r'var paths=.*?, media=',lambda m:'var paths='+json.dumps(seq,ensure_ascii=False)+', media=',s)
 s=s.replace('&& item.getMediaPath()==old.fsName','&& p.inPoint.ticks==0 && p.outPoint.ticks/T==r[3]-r[2] && p.getSpeed()==1 && item.getMediaPath()==old.fsName')
 (B/'link.jsx').write_text(s,encoding='utf-8-sig')
 proof=read(O/'desk-signature/frame.jsx').replace('var frames=[3846]','var frames=[3846,5730,8580,12370,15060,16290,17755]').replace('/tmp/desk-signature/','/tmp/mat-sign/')
 (B/'proof.jsx').write_text(proof,encoding='utf-8-sig')
def confirm():
 def rows_at(p):return json.loads(read(p).splitlines()[0])['value']['#value'].split(' / ')[4].splitlines()
 origs=rows_at(B/'before.txt');after=rows_at(B/'after.txt');assert len(origs)==len(after)
 rep={str(row[3]):str(destination(row[3])) for row in clips}
 expected=[s.rsplit('|',1)[0]+'|'+rep.get(s.rsplit('|',1)[1],s.rsplit('|',1)[1]) for s in origs]
 assert expected==after
 print('Live timeline verified',len(rep),'changed;',len(after),'video track items checked')
 calltext=read(O/'chapter-two/check-captions.py').replace("r=Path('tmp/chapter-two')","r=Path('tmp/mat-sign')")
 exec(calltext,{})
if __name__=='__main__':(stage if sys.argv[1]=='stage' else confirm)()

