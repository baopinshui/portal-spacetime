// Independent scene meshes for the demonstration. Coordinates relative to the sheet centre.
 function diagrams(){
   const z=.055;
   const HH=lin(L/2,my,morph),w0=lin(A,mx,morph),w1=lin(B,mx,morph);
   const yieldPaper=1-ease(k,447,514);
   const half=.50;
   function rect(x1,y1,x2,y2,z,col) {
     if(y1>=y2||x1>=x2)return;
     mesh((u,v)=>put([lin(x1,x2,u),lin(y1,y2,v),z],[0,0,1],u,v),1,1,col,20);
   }
   if(yieldPaper>0){
     const q=warm,ink=[0,112/255,146/255],weight=ease(k,269,310);
     const center=pos-L/2;
     const t=.032,blended=(c,strength=1)=>mix(q,c,yieldPaper*weight*strength);
     function onSheet(x1,y1,x2,y2,z,color){
       rect(x1,Math.max(-HH,y1),x2,Math.min(HH,y2),z,color);
     }
     // The same 9% wash and fine outline as the size comparison on the next desk sheet.
     onSheet(-half,center-half,half,center+half,z+.001,blended(ink,.09));
     for(const side of [-1,1]){
       const x=side*half;
       onSheet(x-.5*t,center-half,x+.5*t,center+half,z+.002,blended(ink));
       const y=center+side*half;
       onSheet(-half-.5*t,y-.5*t,half+.5*t,y+.5*t,z+.002,blended(ink));
     }
     for(const [sg,r,c] of [[-1,w0,[209/255,129/255,4/255]],[1,w1,[0.,135/255,191/255]]]){
       const width=.051*yieldPaper*weight;
       if(width>.00001)rect(-r,sg*HH-.5*width,r,sg*HH+.5*width,z+.003,blended(c));
     }
   }
 }
 function portals(){
   const R=[A,B],gates=[ma,mb].map(p=>sub(p,home)),colors=[[.98,.53,.17],[.16,.78,.91]];
   for(let i=0;i<2;i++){
     const g=gates[i],r=R[i];
     // The disk is rasterized at its scene depth. The radiance of each ray is looked up at its projection.
     mesh((u,v)=>{let t=2*PI*u;return put(add(g,[v*r*cos(t),0,v*r*sin(t)]),[0,-1,0],u,v)},160,1,[1,1,1],21+i);
     function ring(radius,minor,depth,material){
       mesh((u,v)=>{let t=2*PI*u,b=2*PI*v,normal=[cos(t)*cos(b),-sin(b),sin(t)*cos(b)];
        return put(add(add(g,[radius*cos(t),-depth,radius*sin(t)]),mul(normal,minor)),normal,u,v);
       },128,12,colors[i],material);
     }
     ring(r,.052,0,4);ring(r*.976,.021,.029,7);
     // Intersect each of the actual 4 x 4 checker faces with the mouth plane; there is no cap at the cut.
     const N=4,half=.50;
     const toDesk=([x,h,s])=>i===0?[x,s,h]:[-x,-s,h];
     const mapped=p=>add(g,toDesk(sub(p,[0,0,i===0?0:L])));
     for(let axis=0;axis<3;axis++)for(let sign of [-1,1]){
       const normal=[0,0,0];normal[axis]=sign;
       for(let j=0;j<N;j++)for(let l=0;l<N;l++){
         const col=(j+l)%2?[.99,.79,.35]:[.57,.37,.115];
         const lo=mul(normal,half),hi=lo.slice();
         for(const [q,o] of [[(axis+1)%3,j],[(axis+2)%3,l]]){
           lo[q]=half*(2*o/N-1);hi[q]=half*(2*(o+1)/N-1);
         }
         lo[2]+=pos;hi[2]+=pos;
         if(i===0){if(lo[2]>=0)continue;hi[2]=Math.min(hi[2],0);}
         else{if(hi[2]<=L)continue;lo[2]=Math.max(lo[2],L);}
         mesh((u,v)=>{let p=lo.slice();
           for(let [q,t] of [[(axis+1)%3,u],[(axis+2)%3,v]])p[q]=lin(lo[q],hi[q],t);
           return put(mapped(p),toDesk(normal),u,v);
         },1,1,col,23);
       }
     }
   }
 }