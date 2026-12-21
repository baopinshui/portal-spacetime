const fs=require('node:fs'),path=require('node:path'),savedRead=fs.readFileSync,savedWrite=fs.writeFileSync;
fs.readFileSync=function(f,...args){if(path.resolve(f)===path.resolve('proper-portal/geometry.js'))f=path.join(__dirname,'geometry-before.js');return savedRead.call(this,f,...args);};
fs.writeFileSync=function(f,...args){if(path.basename(f)==='thin-sweep-results.json')f=path.join(__dirname,'sweep-before.json');return savedWrite.call(this,f,...args);};
