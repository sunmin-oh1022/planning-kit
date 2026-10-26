const fs=require('fs'),vm=require('vm'),assert=require('assert');
for(const [nw,nh,cw,ch] of [[630,1289,700,670],[1600,900,700,670],[630,1289,300,500]]){
 let badges=0,drawn,props={};
 const img={naturalWidth:nw,naturalHeight:nh,clientWidth:cw,clientHeight:ch,style:{}};
 const layer={replaceChildren(){},append(box,n){badges++;drawn={box,n}}};
 const marked={dataset:{marks:'[{"number":1,"x":0.1,"y":0.2,"w":0.3,"h":0.1}]'},style:{setProperty(k,v){props[k]=v}},querySelector(s){return s==='img'?img:layer}};
 const cover={querySelector(s){return s==='img'?img:null},style:{setProperty(){}}};
 const doc={querySelectorAll(s){return s==='figure'?[cover,marked]:s==='figure[data-marks]'?[marked]:[]},querySelector(){return {value:'',textContent:''}},createElement(){return {style:{}}},images:[]};
 vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),{document:doc,window:{addEventListener(){}},IntersectionObserver:class{observe(){}},location:{hash:''}});
 assert.equal(badges,1);
 const scale=Math.min(cw/nw,ch/nh),w=nw*scale,h=nh*scale,left=(cw-w)/2,top=(ch-h)/2;
 assert.equal(parseFloat(props['--left']),left);assert.equal(parseFloat(props['--top']),top);
 assert.equal(parseFloat(drawn.box.style.left),left+.1*w);assert.equal(parseFloat(drawn.box.style.top),top+.2*h);
 assert.equal(drawn.n.style.left,drawn.box.style.left);assert.equal(drawn.n.style.top,drawn.box.style.top);
 assert.equal(img.style.clipPath,`inset(${top}px ${left}px ${top}px ${left}px round 12px)`);
}
console.log('Portrait / landscape / narrow image centering and badge offsets PASS');
