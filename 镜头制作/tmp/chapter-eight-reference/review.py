from inset import *
def reader(file,isalpha):
    return sp.Popen(args+['-threads','3','-i',file]+([] if isalpha else ['-vf','scale=in_color_matrix=bt709:out_range=pc'])+['-f','rawvideo','-pix_fmt','rgba' if isalpha else 'rgb24','-'],stdout=sp.PIPE)
def take(p,n):
    return np.frombuffer(p.stdout.read(1920*1080*n),np.uint8).reshape((1080,1920,n))
def preview():
    paths=[w/Path(f).name for f in plan[2:]]
    output=root/'视频输出'/(name+'_8秒字幕预览.mp4')
    assert not output.exists()
    cmd=args+['-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','60','-i','pipe:0']+h264(N,'veryfast',14)+[output]
    images=[]
    with reader(paths[0],False) as bk,reader(paths[1],True) as ov,sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for k in range(N):
            back=take(bk,3)
            front=take(ov,4)
            assert np.array_equal(fg(k),front),k
            if k in [0,479]:
                assert np.array_equal(params(),front)
                assert cv.absdiff(back,read_frame(prev[2],64)).mean()<2.
            if k in [0,35,144,240,406,468,479]:
                assert cv.absdiff(back,bg(k)).mean()<3
            result=textify(compose(back,front),499)
            if k in [0,21,35,212,265,444,457,479]:
                images.append(cv.resize(result,(480,270),interpolation=cv.INTER_AREA))
            enc.stdin.write(memoryview(result))
        enc.stdin.close()
        assert not bk.stdout.read(1) and not ov.stdout.read(1)
        assert not bk.wait() and not ov.wait() and not enc.wait()
    details(output,N,False)
    cv.imwrite('final.jpg',np.vstack([np.hstack(images[i:i+4]) for i in (0,4)])[:,:,::-1])
    print('verified visual layers, all 480 decoded transparent frames including source, opacity and HUD matched')
if __name__=='__main__':preview()
