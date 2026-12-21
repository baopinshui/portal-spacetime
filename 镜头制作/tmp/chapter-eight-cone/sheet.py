from studio import *
from PIL import Image
def review(entries,ncolumns,w,out):
 h=round(w*9/16); dst=Image.new('RGB',(ncolumns*w,((len(entries)+ncolumns-1)//ncolumns)*h))
 for j,p in enumerate(entries):
    dst.paste(Image.open(p).resize((w,h),Image.Resampling.LANCZOS),(j%ncolumns*w,j//ncolumns*h))
 dst.save(out,quality=94,subsampling=0)
if __name__=='__main__':
 folder=d/sys.argv[1]; items=[folder/f'{k}.png' for k in sys.argv[4:]] or sorted(folder.glob('*.png'),key=lambda p:int(p.stem))
 review(items,int(sys.argv[2]),int(sys.argv[3]),d/(folder.name+'.jpg'))