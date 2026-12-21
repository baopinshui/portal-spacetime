from produce import *
def check():
    verify(preview,short_out-short_in)
    verify(slow,(slow_out-slow_in)*4)
    times=[-115,-48,-15,-6,0,5,9,13,17,21,25,29,33,37,41,45,54,105,114,131,239,266,280,310,330,363,387,388,418,456]
    items=[];old=None;ds={}
    for j,im in enumerate(edit.decode(preview,0,short_out-short_in,(448,252))):
        k=j+short_in-anchor
        if old is not None:ds[k]=round(cv2.absdiff(old,im).mean(),3)
        old=im
        if k in times:items.append(im)
    print('full RGBA readback samples',len(items))
    print('holds and cut',[(k,ds[k]) for k in [-15,-14,-13,-5,0,5,6,7,8,9,10,11,52,53,54,55,71,101,108,109,110,111,121,122,200,301,328,330,370,386,387,388,389]])
    save('result.jpg',np.vstack([np.hstack(items[i:i+3]) for i in range(0,len(items),3)]))
    im=still(anchor+387-short_in,preview)
    print('MAE last focus vs native cut',cv2.absdiff(im[:972],first_frame()[:972]).mean())
    before=still(anchor+60-short_in,preview)
    after=still(anchor+202-short_in,preview)
    print('static background difference',cv2.absdiff(before[:180],after[:180]).mean())
    slowpics=[]
    ref=still(anchor+21-short_in,preview)
    save('example.jpg',ref,1152)
    for j,im in enumerate(edit.decode(slow,0,(slow_out-slow_in)*4,(448,252))):
        k=j*.25+slow_in
        if k in [-3,6,12,17,22.5,27,33,38.5,41,44,48,59]:slowpics.append(im)
    save('detail.jpg',np.vstack([np.hstack(slowpics[i:i+3]) for i in range(0,len(slowpics),3)]))
if __name__=='__main__':check()
