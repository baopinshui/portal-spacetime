from assemble import *
# The first 469 frames of the master used the earlier, static pair's own return-map kernel.
o=stage/'orbit';o.mkdir(exist_ok=True)
def go():
 if (o/'333.mp4').exists():return
 group('midpoint',keys=range(469))
 group('future',keys=range(469,580))
 files=[shot('midpoint' if k<469 else 'future',k) for k in range(580)]
 with sp.Popen(encoder(o/'333.part.mp4'),stdin=sp.PIPE) as p:
    for f in files:p.stdin.write(f.read_bytes())
    p.stdin.close()
    assert p.wait()==0
 verify(o/'333.part.mp4',580)
 (o/'333.part.mp4').rename(o/'333.mp4')
def swap():
 assert done(333)
 if not (o/'candidate.mp4').exists():
    os.link(output(333),o/'candidate.mp4')
    os.replace(o/'333.mp4',output(333))
 assert done(333)
 print('original control sequence restored',flush=True)
if __name__=='__main__':
 if not (o/'candidate.mp4').exists():
    go()
    while not output(333).exists():time.sleep(10)
    swap()
