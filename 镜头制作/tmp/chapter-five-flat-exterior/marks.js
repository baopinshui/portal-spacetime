  const crossMark=new Image();
  crossMark.src='data:image/png;base64,__CHAPTER_ONE_CROSS__';
  window.deskMarkReady=crossMark.decode();

  const checkMark=document.createElement('canvas');
  checkMark.width=430;checkMark.height=398;
  const checkInk=checkMark.getContext('2d');
  checkInk.lineCap='round';checkInk.lineJoin='round';
  checkInk.beginPath();
  checkInk.moveTo(12,211);checkInk.lineTo(173,383);checkInk.lineTo(418,14);
  checkInk.strokeStyle='#191517';checkInk.lineWidth=23;checkInk.stroke();
  checkInk.strokeStyle='#68ed90';checkInk.lineWidth=17.5;checkInk.stroke();

  function drawMarks(phase){
    if(!phase.check&&!phase.cross)return;
    const mark=phase.check?checkMark:crossMark;
    ctx.save();
    ctx.globalAlpha=phase.check||phase.cross;
    ctx.drawImage(mark,1480-mark.width/2,485-mark.height/2);
    ctx.restore();
  }
