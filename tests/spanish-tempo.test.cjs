const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
for(const path of ["cuentos-de-la-selva-es.html","fabulas-literarias-es.html","la-edad-de-oro-es.html","raton-perez-es.html"]){
 const html=fs.readFileSync(path,'utf8');
 for(const [,js] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new vm.Script(js,{filename:path});
 assert.match(html,/id="speedview">0\.9×/);
 assert.match(html,/u\.rate=state\.speed/);
 const stateCode=html.match(/let state=\{[^\n]+\};\ntry\{Object\.assign\(state,[^\n]+/)[0];
 for(const [saved,expected] of [[{},0.9],[{speed:1,page:7,bookmark:3},0.9],[{speed:0.75},0.75],[{speed:1,spanishTempoVersion:1},1]]){
  let stored=JSON.stringify(saved);const ctx={STORAGE:'test',localStorage:{getItem:()=>stored,setItem:(_,value)=>stored=value}};
  vm.runInNewContext(stateCode,ctx);const actual=JSON.parse(stored);assert.equal(actual.speed,expected,path);assert.equal(actual.spanishTempoVersion,1);if(saved.page!==undefined)assert.equal(actual.page,saved.page);if(saved.bookmark!==undefined)assert.equal(actual.bookmark,saved.bookmark);
 }
}
console.log('Spanish tempo and preference migration passed.');
