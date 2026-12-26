// Check local report destinations and all route/moment combinations without a server.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname,'..');
const html = fs.readFileSync(path.join(root,'index.html'),'utf8');
const links = [...html.matchAll(/(?:src|href)="([^"]+)"/g)].map(x=>x[1]);
function verify(f) {
  const file=path.resolve(root,f);
  assert(fs.existsSync(file) && fs.statSync(file).size>0, f);
}
for(const f of links) {
  if(f.startsWith('#')) assert(html.includes('id="'+f.slice(1)+'"'));
  else verify(f);
}
const doc={};
for (const [,key] of html.matchAll(/id="([^"]+)"/g)) {
  assert(!doc[key]);doc[key]={};
}
for (const [,key,body] of html.matchAll(/<select id="([^"]+)">([\s\S]*?)<\/select>/g)) {
 const options=[...body.matchAll(/<option value="([^"]+)"( selected)?>([^<]*)<\/option>/g)]
   .map(([,value,sel,textContent])=>({value,selected:!!sel,textContent}));
 doc[key]={options,selectedIndex:options.findIndex(x=>x.selected),
   get value(){return this.options[this.selectedIndex].value},
   get selectedOptions(){return [this.options[this.selectedIndex]]}};
}
vm.runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],{document:{getElementById:k=>doc[k]}});
assert.equal(doc.frame.textContent,'Quadro 12019');
assert.equal(doc.route.options.length,9);
assert.equal(doc.step.options.length,14);
const tested = new Set();
for(let i=0;i<9;i++){
 doc.route.selectedIndex=i;doc.route.onchange();
 for(let j=0;j<14;j++){
   const n=doc.frame.textContent.split(' ')[1];
   for (const region of ['NTSC','PAL']){
     const file=doc['i'+region].src;
     assert.equal(file,'final/frames/t271f-'+region+'/'+doc.route.value+'/gx-'+n+'.png');
     assert.equal(file,doc['a'+region].href);
     verify(file);
     const png=fs.readFileSync(path.join(root,file));
     assert.equal(png.readUInt32BE(16),256);
     assert.equal(png.readUInt32BE(20),224);
     tested.add(file);
   }
   doc.next.onclick();
 }
 doc.prev.onclick();assert.equal(doc.step.selectedIndex,8);
 doc.next.onclick();assert.equal(doc.step.selectedIndex,9);
}
assert.equal(tested.size,252);
console.log('OK',links.length,'local links and anchors, 126 selections,',tested.size,'native frames');
