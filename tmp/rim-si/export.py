from pathlib import Path
import av

src = next(Path('tmp/rim-si/manim').rglob('ThinGateSI.mov'))
dst = Path('剪辑/视频/第三节_薄门静能代入数值.mov')
with av.open(str(src)) as inp, av.open(str(dst),'w',options={'movflags':'+faststart'}) as out:
    stream=inp.streams.video[0]
    assert stream.average_rate==60
    # Manim rounds floating-point animation durations up occasionally.
    # Absorb any excess at the final static hold, after the last animation.
    assert 1595 <= stream.frames <= 1605, stream.frames
    step=int(1/stream.average_rate/stream.time_base)
    target=out.add_stream_from_template(stream)
    for packet in inp.demux(stream):
        if packet.pts is None or packet.pts//step>=1595:
            continue
        packet.stream=target
        out.mux(packet)
with av.open(str(dst)) as c:
    s=c.streams.video[0]
    assert (s.width,s.height,s.frames,s.average_rate)==(1920,1080,1595,60)
    print(dst,s.frames,s.format.name)
