const fs=require('fs'),p=require('path'),old=fs.readFileSync;
fs.readFileSync=function(name,...args){try{return old.call(fs,name,...args)}catch(err){if(err.code==='ENOENT'&&typeof name==='string'&&p.resolve(name).startsWith(__dirname+p.sep)){return old.call(fs,p.join(__dirname,'..',p.relative(__dirname,name)),...args)}throw err}};
