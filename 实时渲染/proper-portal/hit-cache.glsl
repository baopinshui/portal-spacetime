PM pmHitFrame;vec4 pmHitEvent,pmHitK;int pmHitMouth=-1;
void pmHitData(int m,vec4 X,vec4 K,out PM frame,out vec4 event,out vec4 tangent){if(pmHitMouth==m){frame=pmHitFrame;event=pmHitEvent;tangent=pmHitK;}else{event=pmLocate(m,X,frame);tangent=pmInverse(frame,K);}}
