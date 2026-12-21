from dynamics import *
assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
prev=w/'saved-before.prproj'
assert not prev.exists()
shutil.copy2(pr,prev)
pos=int((w/'position.txt').read_text('utf-8-sig'))
assert same(full,before(full)) and same(srt,before(srt))
assert tree(prev)[1:]==tree(before(pr))[1:]
stage(prev,pos)
verify(prev,w/'stage.prproj',w/full.name,w/srt.name)
done=[]
try:
    for target,staged,prior in [(full,w/full.name,before(full)),(srt,w/srt.name,before(srt)),(pr,w/'stage.prproj',prev)]:
        out=w/('put-'+target.name);shutil.copy2(staged,out)
        assert same(src,before(src)) and same(target,prior)
        os.replace(out,target)
        done.append((target,prior))
    verify(prev,pr,full,srt)
except BaseException:
    for f,prior in reversed(done):shutil.copy2(prior,f)
    raise
print('installed',pos//T,'->',remap(pos)//T)

