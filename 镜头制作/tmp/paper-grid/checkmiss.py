exec(open('tmp/paper-grid/measure.py',encoding='utf-8-sig').read());ys,xs=np.where(roi&(cv2.dilate(m,np.ones((7,7),'uint8'))==0));print(list(zip(xs.tolist(),ys.tolist()))[::3])
