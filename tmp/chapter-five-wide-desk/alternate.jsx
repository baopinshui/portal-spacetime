(function(){app.enableQE();var q=qe.project.getActiveSequence(),s=app.project.activeSequence,t=new Time(),u=new Time(),r=[];t.ticks=String(60580*4233600000);u.ticks='4233600000';var tc=t.getFormatted(u,108);
for(var j=0;j<3;j++){var fmt=['JPEG','BMP','TIFF'][j],f=File('D:/传送门/tmp/chapter-five-wide-desk/preview.'+['jpg','bmp','tiff'][j]);try{r.push([fmt,q['exportFrame'+fmt](tc,f.fsName),f.exists])}catch(e){r.push(String(e))}}
return r.join('|');})()
