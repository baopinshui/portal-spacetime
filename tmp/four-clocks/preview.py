from pathlib import Path
import subprocess, imageio_ffmpeg
p=Path('tmp/four-clocks')
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(41135-38329),'-i',str(p/'delivery'/'f%04d.jpg'),'-frames:v',str(41537-41135),'-an','-vf','scale=960:540:in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-movflags','+faststart',str(p/'揭晓镜头.mp4')],check=True)
