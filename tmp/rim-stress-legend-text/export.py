from pathlib import Path
import av

source = next(Path("tmp/rim-stress-31/manim").rglob("RimStress3D.mov"))
output = Path("剪辑/视频/第三节_门框张量推导与主压强图例.mov")
# Cairo rounded one segment up a frame. Remove a duplicate during a still hold.
with av.open(str(source)) as inp, av.open(str(output), "w", options={"movflags":"+faststart"}) as out:
    stream = inp.streams.video[0]
    target = out.add_stream_from_template(stream)
    step = int(1 / stream.average_rate / stream.time_base)
    assert stream.frames == 1759
    for packet in inp.demux(stream):
        if packet.pts is None:
            continue
        frame = packet.pts // step
        if frame == 199:
            continue
        if frame > 199:
            packet.pts -= step
            packet.dts -= step
        packet.stream = target
        out.mux(packet)


