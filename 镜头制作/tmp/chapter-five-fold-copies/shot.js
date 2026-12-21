window.foldFrame = (() => {
  const rad = Math.PI/180;
  const params = {R:2,a:1,h:.45};
  const g = PortalPaperFilm.geometry(params);
  const scale = Math.max(1,g.X/3.6);
  const deskZ = -g.h-.032, cy = g.Y+Math.PI*g.h/2;
  const deskYaw = Math.atan2(-1.13,.08);
  const co=Math.cos(deskYaw), si=Math.sin(deskYaw);
  const vector = ([x,y,z]) => [scale*(co*x-si*y),scale*(si*x+co*y),scale*z];
  const world = p => PortalStudioCore.add([0,cy,deskZ],vector(p));
  const ease = (k,a,b) => {
    const t = Math.min(1,Math.max(0,(k-a)/(b-a)));
    return t*t*t*(10+t*(-15+6*t));
  };
  const viewTarget=[0,1.1,1.27], radius=15.45*Math.cos(36*rad), elevation=15.45*Math.sin(36*rad);
  const travel=t=>.64*t+1.51*1.8*(-Math.expm1(-t/1.8));
  const initialAz=-4+2.15*476/60-travel(296/60);
  const opts={params,local:0,shot:{duration:54}};
  const output=document.createElement('canvas');
  output.width=1920;output.height=1080;
  const ctx=output.getContext('2d',{alpha:false});
  const offsets=[5,-8,2,9,-4,7,-2,-6,3,-9,1,6];
  function rotation(x,y,z){
    const sx=Math.sin(x),cx=Math.cos(x),sy=Math.sin(y),cy=Math.cos(y),sz=Math.sin(z),cz=Math.cos(z);
    return [cz*cy,sz*cy,-sy,cz*sy*sx-sz*cx,sz*sy*sx+cz*cx,cy*sx,
      cz*sy*cx+sz*sx,sz*sy*cx-cz*sx,cy*cx];
  }
  function construction(k){
    const fold=ease(k,2,133),cut=ease(k,133,213);
    const arc=ease(k,209,259),sweep=ease(k,237,351);
    return {fold,cut,arc,sweep,lift:.91,softPaper:1,guide:.40*(1-ease(k,335,385)),ink:0,relief:.55*arc};
  }
  function leafCentre(state){
    const half=Math.PI*state.fold/2, sinc=half===0?1:Math.sin(half)/half;
    const bend=Math.PI*g.h;
    const freeY=g.Y+bend*sinc*Math.cos(half)+g.Y*Math.cos(2*half);
    const freeRise=bend*sinc*Math.sin(half)+g.Y*Math.sin(2*half);
    return [0,(cy+freeY/2)/2,.045-g.h+state.lift/2+freeRise/4];
  }
  return k => {
    const az=(initialAz+travel((151+408+k)/60))*rad;
    const eye=world([viewTarget[0]+radius*Math.sin(az),viewTarget[1]-radius*Math.cos(az),viewTarget[2]+elevation]);
    const target=world(viewTarget);
    const forward=PortalStudioCore.unit(PortalStudioCore.sub(target,eye));
    window.filmCamera={eye,target,fov:37};
    window.paperState=construction(k);
    window.showPaper=true;
    // Keep the echoes around the paper's moving centre throughout the fold.
    const centre=leafCentre(window.paperState);
    const spread=ease(k,3,104), displacement=2*spread, opacity=.18*ease(k,9,92);
    const copies=[];
    if(opacity>0){
      for(let j=0;j<offsets.length;j++){
        const u=(j+.5)/offsets.length, z=1-2*u, horizontal=Math.sqrt(1-z*z);
        const bearing=j*2.39996323+.64;
        const phase=2*Math.PI*(k/60/(3.3+.17*(j%5))+.382*j);
        const a=bearing+.14*Math.sin(.62*phase+j);
        const reach=.71+.29*(.5+.5*Math.sin(2.34*j+.4));
        const x=.46*reach*horizontal*Math.cos(a)+.057*Math.sin(phase+.9);
        const y=.35*reach*horizontal*Math.sin(a)+.060*Math.sin(.79*phase+1.93*j);
        const h=.11+.29*z+.062*Math.sin(.91*phase+1.27*j);
        const offset=vector([x*displacement,y*displacement,h*displacement]);
        const tilt=(.034+.019*z)*spread;
        const attitude=rotation(tilt*(.72*Math.cos(bearing)+.52*Math.sin(.77*phase)),
          tilt*(.78*Math.sin(bearing)+.46*Math.cos(.83*phase+j)),
          (.033*Math.sin(bearing)+.021*Math.sin(.73*phase))*spread);
        const state=construction(k+offsets[j]),pivot=leafCentre(state);
        copies.push({state,pivot,offset:PortalStudioCore.add(offset,PortalStudioCore.sub(centre,pivot)),
          rotation:attitude,opacity:opacity*(.77+.23*(.5+.5*Math.sin(.57*phase+bearing))),
          depth:PortalStudioCore.dot(offset,forward)});
      }
    }
    window.paperCopies=copies.sort((a,b)=>b.depth-a.depth);
    ctx.drawImage(PortalPaperRender.frame(1920,1080,opts),0,0);
    return output.toDataURL('image/jpeg',.975).split(',')[1];
  };
})();
