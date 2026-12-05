from pathlib import Path
import subprocess, imageio_ffmpeg
p=Path('tmp/four-clocks-dolly')
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(40500-38329),'-i',str(p/'delivery'/'f%04d.jpg'),'-frames:v',str(40945-40500),'-an','-vf','scale=960:540:in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-movflags','+faststart',str(p/'穿门与后拉.mp4')],check=True)
