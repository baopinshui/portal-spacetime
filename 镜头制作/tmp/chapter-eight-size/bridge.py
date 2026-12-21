from output import *
old=json.loads((w.parent/'chapter-eight-pocket/edits.json').read_text('utf8'))
links=[[l,r,src,'第八节_'+name,v] for (l,r,src,_,v),name in zip(old,['钢块叠化至纸面.mp4','口袋维度引片淡出.mov','口袋维度红叉淡出.mov'])]
(w/'relinks.json').write_text(json.dumps(links,ensure_ascii=False),'utf8')
for l,r,src,name,v in links:
 dest=w/name
 if not dest.exists():
    temp=w/('tmp_'+name)
    if v:
        sp.run([ff,'-v','error','-y','-i',media/src,'-an','-vf',f'fade=t=out:start_frame={140030-l}:nb_frames=42:alpha=1','-c:v','qtrle','-pix_fmt','argb','-g','120','-movflags','+faststart',temp],check=True)
        info=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams',temp]))['streams'][0]
        assert [info[k] for k in ('width','height','r_frame_rate','nb_frames','pix_fmt')]==[1920,1080,'60/1',str(r-l),'argb']
    else:
        with sp.Popen([ff,'-v','error','-i',media/src,'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-frames:v','44','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE) as decoder, en.encode(temp) as f:
            for k in range(l,r):
                if k-l<44:bg=np.frombuffer(decoder.stdout.read(desk.size),np.uint8).reshape(desk.shape)
                u=ease(k,139960,140030)
                f.write(memoryview(bg if u==0 else desk if u==1 else cv2.addWeighted(bg,1-u,desk,u,0)))
        en.proof(temp,r-l)
    temp.rename(dest)
 publish(name)
 print(name,flush=True)
