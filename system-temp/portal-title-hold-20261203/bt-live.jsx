#target aftereffects
(function(){
var file=File('C:/Users/bcy00/AppData/Local/Temp/portal-title-hold-20261203/ae-info.txt');file.open('w');file.writeln(BridgeTalk.getTargets());file.close();
var target=BridgeTalk.getSpecifier('premierepro')||'premierepro';
var b=new BridgeTalk();b.target=target;b.body='$.evalFile(File("C:/Users/bcy00/AppData/Local/Temp/portal-title-hold-20261203/live.jsx"));';
b.onError=function(x){var e=File('C:/Users/bcy00/AppData/Local/Temp/portal-title-hold-20261203/ae-error.txt');e.open('w');e.write(x.body);e.close();};b.send(15);
})();
