from deliver import *
def still(p,k,alpha=False):
 fmt='rgba' if alpha else 'rgb24'
 args=ffargs()+['-ss',str(k/60.),'-i',p,'-an','-frames:v','1']
 if not alpha:args+=['-vf','scale=in_color_matrix=bt709:out_range=pc']
 raw=sp.check_output(args+['-pix_fmt',fmt,'-f','rawvideo','-'])
 return np.frombuffer(raw,np.uint8).reshape(1080,1920,4 if alpha else 3)
