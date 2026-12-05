from pathlib import Path
import av
import sys

p=Path('tmp/rim-readable')
for folder,scene,name,count in [
    ('limit-final','ThinGateEnergy','第三节_总静能薄门极限_公式衬底.mov',543),
    ('si','ThinGateSI','第三节_薄门静能代入数值_连续底.mov',1595),
]:
    if '--limit' in sys.argv and folder=='si':
        continue
    src=next((p/folder).rglob(scene+'.mov'))
    dst=Path('剪辑/视频')/name
    with av.open(str(src)) as inp, av.open(str(dst),'w',options={'movflags':'+faststart'}) as out:
        s=inp.streams.video[0]
        assert s.average_rate==60 and count<=s.frames<=count+5,(s.frames,count)
        step=int(1/s.average_rate/s.time_base)
        target=out.add_stream_from_template(s)
        for packet in inp.demux(s):
            if packet.pts is None or packet.pts//step>=count:
                continue
            packet.stream=target
            out.mux(packet)
    with av.open(str(dst)) as c:
        s=c.streams.video[0]
        assert (s.width,s.height,s.frames,s.average_rate)==(1920,1080,count,60)
        print(name,s.frames,s.format.name)
