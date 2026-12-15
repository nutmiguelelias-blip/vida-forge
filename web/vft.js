// VFT1 portátil. Procesa los bytes elegidos por el usuario en memoria local.
(() => {
"use strict"
const LIMIT=64*1024*1024, EXTRA=112
const bytes = (data,limit=LIMIT) => {
  if(!(data instanceof Uint8Array)||data.length>limit) throw Error("size")
}
const concat = (...parts) => {
  const out=new Uint8Array(parts.reduce((a,p)=>a+p.length,0))
  let offset=0
  for(const part of parts){out.set(part,offset);offset+=part.length}
  return out
}
function equal(a,b) {
  if(a.length!==b.length)return false
  let x=0
  for(let i=0;i<a.length;i++)x|=a[i]^b[i]
  return x===0
}
async function digest(raw) {
  if(!globalThis.crypto?.subtle) throw Error("crypto")
  return new Uint8Array(await crypto.subtle.digest("SHA-256",raw))
}
const hex = bytes => Array.from(bytes,x=>x.toString(16).padStart(2,"0")).join("")
function xor(a,b){
  const out=a.slice()
  for(let i=0;i<Math.min(a.length,b.length);i++) out[i]^=b[i]
  return out
}
function splice(a,b) {
  let i=0, j=0
  const n=Math.min(a.length,b.length)
  while(i<n && a[i]===b[i]) i++
  while(i+j<n && a[a.length-j-1]===b[b.length-j-1]) j++
  const head=new Uint8Array(8), v=new DataView(head.buffer)
  v.setUint32(0,i);v.setUint32(4,j)
  return concat(head,a.subarray(i,a.length-j))
}
async function convert(raw,expand,cap) {
  const transformer=expand?new DecompressionStream("deflate"):new CompressionStream("deflate")
  const reader=new Blob([raw]).stream().pipeThrough(transformer).getReader()
  const chunks=[]
  let size=0
  for(;;){
    const {value,done}=await reader.read()
    if(done)break
    size+=value.length
    if(size>cap){
      try{await reader.cancel()}catch{}
      if(expand)throw Error("damaged")
      return null
    }
    chunks.push(value)
  }
  if(expand&&size!==cap) throw Error("damaged")
  return concat(...chunks)
}
async function inspect(t) {
  bytes(t,LIMIT+EXTRA)
  const v=new DataView(t.buffer,t.byteOffset,t.byteLength)
  if(t.length<EXTRA||v.getUint32(0)!==0x56465431||t[5]||t[6]||t[7]||t[4]>6)throw Error("damaged")
  const n=v.getUint32(8),m=v.getUint32(12)
  if(n>LIMIT||m>LIMIT)throw Error("size")
  if(t.length>n+EXTRA||!equal(await digest(t.subarray(0,-32)),t.subarray(-32)))throw Error("damaged")
  return {method:t[4],n,m,source:hex(t.subarray(16,48)),edit:hex(t.subarray(48,80)),size:t.length}
}
async function restore(edit,t) {
  bytes(edit)
  const info=await inspect(t)
  if(info.method>4)throw Error("pillow")
  if(info.m!==edit.length||info.edit!==hex(await digest(edit)))throw Error("wrong")
  const data=t.subarray(80,-32)
  let out
  if(info.method===0){
    if(data.length!==0)throw Error("damaged")
    out=edit.slice()
  }else if(info.method===1)out=data.slice()
  else if(info.method===2||info.method===3){
    if(!globalThis.DecompressionStream)throw Error("codec")
    try{out=await convert(data,true,info.n)}catch{throw Error("damaged")}
    if(info.method===3)out=xor(out,edit)
  }else{
    if(data.length<8) throw Error("damaged")
    const v=new DataView(data.buffer,data.byteOffset,data.byteLength)
    const a=v.getUint32(0),b=v.getUint32(4)
    if(a+b>Math.min(info.n,edit.length)||a+b+data.length-8!==info.n)throw Error("damaged")
    out=concat(edit.subarray(0,a),data.subarray(8),edit.subarray(edit.length-b))
  }
  if(out.length!==info.n||hex(await digest(out))!==info.source)throw Error("damaged")
  return out
}
async function create(source,edit){
  bytes(source);bytes(edit)
  let type=1,data=source
  function candidate(code,payload){
    if(payload&&payload.length<data.length){type=code;data=payload}
  }
  if(equal(source,edit)){type=0;data=new Uint8Array(0)}
  else {
    if(globalThis.CompressionStream&&globalThis.DecompressionStream){
      candidate(2, await convert(source,false,data.length))
      candidate(3, await convert(xor(source,edit),false,data.length))
    }
    candidate(4,splice(source,edit))
  }
  const header=new Uint8Array(80), v=new DataView(header.buffer)
  v.setUint32(0,0x56465431);header[4]=type
  v.setUint32(8,source.length);v.setUint32(12,edit.length)
  header.set(await digest(source),16);header.set(await digest(edit),48)
  const body=concat(header,data)
  const ticket=concat(body,await digest(body))
  if(!equal(await restore(edit,ticket),source))throw Error("damaged")
  return ticket
}
globalThis.VFT=Object.freeze({create,restore,inspect,LIMIT,EXTRA})
})()
