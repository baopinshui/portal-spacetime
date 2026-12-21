const sizes=[960,1080], can=()=>{const c=document.createElement('canvas');[c.width,c.height]=sizes;return c};
const oldCanvas=can(),newCanvas=can(),pack=can(),oldCtx=oldCanvas.getContext('2d',{willReadFrequently:true}),newCtx=newCanvas.getContext('2d',{willReadFrequently:true}),packCtx=pack.getContext('2d');
const renderer=window.paintDiameter;
window.paintDiameter=t=>{
 window.inkMode=0;
 let panel=renderer(t);
 oldCtx.drawImage(panel,0,0);
 window.inkMode=1;
 panel=renderer(t);newCtx.drawImage(panel,0,0);
 const w=panel.width,h=panel.height;
 const before=oldCtx.getImageData(0,0,w,h),after=newCtx.getImageData(0,0,w,h),p=before.data,q=after.data;
 let xmin=w,ymin=h,xmax=-1,ymax=-1;
 for(let y=0;y<h;y++){for(let x=0;x<w;x++){let i=4*(y*w+x);if(Math.abs(p[i]-q[i])>2||Math.abs(p[i+1]-q[i+1])>2||Math.abs(p[i+2]-q[i+2])>2){xmin=Math.min(xmin,x);xmax=Math.max(xmax,x);ymin=Math.min(ymin,y);ymax=y;}}}
 window.diff=null;
 if(xmax>=xmin){xmin=Math.max(0,xmin-6);ymin=Math.max(0,ymin-6);xmax=Math.min(w-1,xmax+6);ymax=Math.min(h-1,ymax+6);
 const cw=xmax-xmin+1,ch=ymax-ymin+1;pack.width=cw;pack.height=ch*2;packCtx.drawImage(oldCanvas,xmin,ymin,cw,ch,0,0,cw,ch);packCtx.drawImage(newCanvas,xmin,ymin,cw,ch,0,ch,cw,ch);
 window.diff={x:xmin,y:ymin,png:pack.toDataURL().split(',')[1]};}
 window.lastPanel=panel;return panel;
};
