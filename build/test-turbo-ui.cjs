const fs = require('node:fs');
const assert = require('node:assert/strict');
const source = fs.readFileSync(process.argv[2], 'utf8');
const options = [];
class Option {
  constructor(name, title) { this.option = name; this.title = title; this.values = []; }
  value(value, title) { this.values.push({value, title}); }
  depends() {}
}
class Section {
  option(kind, name, title) { const o = new Option(name, title); options.push(o); return o; }
}
const first = {parentNode:{insertBefore(){}}};
class Map {
  section() { return new Section(); }
  chain() {}
  render() { return Promise.resolve({querySelector(){return first;}}); }
}
const globals = {
  view:{extend(v){return v;}},
  form:{Map, TypedSection:class {}, RichListValue:class {}, ListValue:class {}, Flag:class {}},
  rpc:{declare(){return async()=>({});}},
  L:{hasSystemFeature(){return true;}, bind(fn,self){return fn.bind(self);}},
  uci:{get(){return undefined;},set(){},unset(){},add(){}},
  E(){return {textContent:''};},
  poll:{add(){}}, fs:{}, _(s){return s;}
};
String.prototype.format = function(...args) {let i=0; return this.replace(/%s/g,()=>args[i++]);};
(async()=>{
  const page = new Function(...Object.keys(globals), source)(...Object.values(globals));
  await page.render([{hasHWFLOWOFFLOADING:true, hasIPV6:true}, {ecm_available:false,hnat_available:false}]);
  const offload = options.find(o=>o.option==='offloading_type');
  assert(offload);
  assert.deepEqual(offload.values.map(x=>x.value), ['0','1']);
  assert(!options.some(o=>/Hardware offloading/.test(o.title)));
  assert(!offload.values.some(o=>/Hardware/.test(o.title)));
  offload.write('defaults','2');
  console.log('PASS: TurboACC renders software/none only, even if backend reports hardware capability');
})().catch(e=>{console.error(e);process.exitCode=1;});
