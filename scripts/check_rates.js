// Recibe solo imágenes de control creadas por scripts.rate_browser_check.
const fs=require("fs"),assert=require("node:assert/strict")
const {simulate}=require("../web/ask-core.js"),R=require("../web/rates-core.js")
for(const id of ["chart","random","color","clip"]){
 const p=require('node:path').join(process.argv[2],id)+'/'
 const x=fs.readFileSync(p+'x.bin'),seed=870341
 const t=Date.now()
 const sim=simulate(x,256,seed)
 fs.writeFileSync(p+'y.bin',Buffer.from(sim.received.buffer))
 const model=R.lab(x,sim)
 const log={}
 for(const [name,b] of [["none",0],["fixed",0],["ideal",1],["packet",1],...Array.from({length:9},(_,i)=>i+1).flatMap(j=>(j==1?["sparse","group","matched"]:["field","sparse","group","matched"]).map(z=>[z,j]))]){
   const result=model.trial(name,b)
   const k=name+'-'+b
   log[k]=[result.mse,result.exact,result.changed,result.dropped,result.extra,result.bytes]
   fs.writeFileSync(p+k+'.bin',result.rgb)
   if(name==="fixed"||name==="matched")fs.writeFileSync(p+k+'-mask.bin',sim.ask("edge",name==="fixed"?1638:Math.floor(16384*(b-1)/81)).mask)
 }
 assert.equal(Object.keys(log).length,39)
 fs.writeFileSync(p+'web.json',JSON.stringify(log))
 console.log(id,Date.now()-t,"ms",log["fixed-0"][0],log["group-1"][0],log["field-9"][0])
}
