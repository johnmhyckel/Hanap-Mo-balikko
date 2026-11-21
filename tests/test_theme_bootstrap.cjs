const vm=require('node:vm');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../theme_payload/theme_head.html'),'utf8').match(/<script[^>]*>([\s\S]*?)<\/script>/)[1];
let assertions=0;
function eq(a,b){assert.equal(a,b);assertions++;}
function harness(options={}){
  const attrs={},listeners={},mediaListeners=[];
  const data=new Map();if(options.saved!==undefined)data.set('hanapmo.admin.theme.v1',options.saved);
  const events=[];
  const root={setAttribute(k,v){attrs[k]=v;},style:{},classList:{add(){},remove(){}}};
  const media={matches:!!options.dark,addEventListener(type,fn){mediaListeners.push(fn);}};
  const window={matchMedia(){return media;},localStorage:{getItem(k){if(options.readFails)throw Error('blocked');return data.get(k)||null;},setItem(k,v){if(options.writeFails)throw Error('quota');data.set(k,v);}},
    setTimeout(){return 1;},clearTimeout(){},addEventListener(type,fn){(listeners[type]??=[]).push(fn);},
    dispatchEvent(event){events.push(event);(listeners[event.type]||[]).forEach(fn=>fn(event));}};
  const meta={content:'light'};
  const sandbox={window,document:{documentElement:root,querySelector(){return meta;}},CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail;}}};
  vm.runInNewContext(source,sandbox);
  return {api:window.HanapMoAdminTheme,attrs,root,meta,data,events,
    os(dark){media.matches=dark;mediaListeners.forEach(fn=>fn({matches:dark}));},
    storage(value,key='hanapmo.admin.theme.v1'){(listeners.storage||[]).forEach(fn=>fn({key,newValue:value}));}};
}
let h=harness();eq(h.api.getMode(),'system');eq(h.attrs['data-admin-theme'],'light');
h=harness({dark:true});eq(h.attrs['data-admin-theme'],'dark');eq(h.meta.content,'dark');eq(h.root.style.colorScheme,'dark');
h=harness({saved:'light',dark:true});eq(h.api.getResolved(),'light');h.os(false);h.os(true);eq(h.api.getResolved(),'light');
h=harness({saved:'dark',dark:false});eq(h.api.getResolved(),'dark');h.os(false);eq(h.api.getResolved(),'dark');
h=harness({saved:'system',dark:false});h.os(true);eq(h.attrs['data-admin-theme'],'dark');h.os(false);eq(h.api.getResolved(),'light');
h.api.setMode('dark');eq(h.data.get('hanapmo.admin.theme.v1'),'dark');eq(h.attrs['data-admin-theme-mode'],'dark');eq(h.events.at(-1).detail.resolved,'dark');
h.api.setMode('system');eq(h.data.get('hanapmo.admin.theme.v1'),'system');h.os(true);eq(h.api.getResolved(),'dark');
h=harness({saved:'unrecognized',dark:true});eq(h.api.getMode(),'system');eq(h.api.getResolved(),'dark');
h=harness({readFails:true,dark:true});eq(h.api.getResolved(),'dark');eq(h.api.canPersist(),false);
h=harness({writeFails:true});h.api.setMode('dark');eq(h.api.getResolved(),'dark');eq(h.api.canPersist(),false);eq(h.data.has('hanapmo.admin.theme.v1'),false);
h=harness({saved:'light'});h.api.setMode('bogus');eq(h.api.getMode(),'light');
h.storage('dark');eq(h.api.getMode(),'dark');eq(h.api.getResolved(),'dark');
h.storage('system');h.os(true);eq(h.api.getResolved(),'dark');
h.storage('light','unrelated.key');eq(h.api.getMode(),'system');
h.storage(null,null);eq(h.api.getMode(),'system');
h.storage('light');eq(h.api.getMode(),'light');
h.storage(null);eq(h.api.getMode(),'system');
eq(h.events.every(e=>e.type==='hanapmo:admin-theme-change'),true);
console.log(JSON.stringify({bootstrap_assertions_passed:assertions}));
