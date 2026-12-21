// Cache only parameters of the certified return map, never pixel results.
let flowKey='',flowData=null;
function bindReturnFlow(i,k,eta,R,a,h,markers){
 const key=[k,eta,R,a,h].join('/');
 if(key!==flowKey){flowKey=key;flowData=k?returnFlow(R,a,h,k,eta):null;}
 if(!flowData){uniform('uCapFlow','uniform4fv',[0,0,0,0]);return;}
 uniform('uCapFlow','uniform4fv',[i,k,eta,flowData.span]);
 const side=markers&&.95*a<markers.radius*R,plate=markers&&.95*a<markers.label[2]*R;
 uniform('uCapTube','uniform4fv',[R,a,side?markers.side:0,side?markers.radius:0]);
 uniform('uCapPlaque','uniform4fv',plate?[markers.top,...markers.label]:[0,0,0,0]);
 uniform('uCapOrbit[0]','uniform4fv',flowData.tab);
}
