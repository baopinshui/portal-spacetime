import subprocess,imageio_ffmpeg,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
d=Path('tmp/seam-audit')
def decode(name):
 p=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-xerror','-threads','3','-i',str(d/name/'fixed.mp4'),'-map','0:v:0','-f','null','-'],capture_output=True)
 assert p.returncode==0,(name,p.stderr);print(name,'decoded',flush=True)
with ThreadPoolExecutor(2) as ex:list(ex.map(decode,sys.argv[1:]))
