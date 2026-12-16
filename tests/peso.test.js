"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const check=require("../web/peso-core.js");
const known=require("../results/census/weights.json");

function validate(w,r,m){
  assert.equal(r.safe,false);
  assert.notDeepEqual(r.first,r.second);
  for(const [i,x] of [r.first,r.second].entries()){
    assert.equal(x.length,4);
    assert.ok(x.every(v=>Number.isInteger(v)&&v>=0&&v<=m));
    const clean=[x.reduce((a,b)=>a+b,0),x.reduce((v,a,k)=>v+w[k]*a,0)];
    assert.deepEqual(clean,r.clean[i]);
    assert.deepEqual(clean.map((v,k)=>v+r.errors[i][k]),r.common);
    assert.ok(r.errors[i].every(v=>[-1,0,1].includes(v)));
  }
}

function brute(w,m){
  const seen=new Set();
  for(let a=0;a<=m;a++)for(let b=0;b<=m;b++)
  for(let c=0;c<=m;c++)for(let d=0;d<=m;d++){
    const s=a+b+c+d, y=w[0]*a+w[1]*b+w[2]*c+w[3]*d;
    for(let u=-1;u<=1;u++)for(let v=-1;v<=1;v++){
      const key=(s+u)+"/"+(y+v);
      if(seen.has(key))return false;
      seen.add(key);
    }
  }
  return true;
}

test("El buscador de diferencias concuerda con observaciones exhaustivas pequeñas",()=>{
  let z=37;
  function next(){z=(Math.imul(1664525,z)+1013904223)>>>0;return z;}
  for(let m=1;m<=4;m++)for(let j=0;j<150;j++){
    const w=Array.from({length:4},()=>next() % [21,71,911,4294967296][j%4]);
    const r=check(w,m);
    assert.equal(r.safe,brute(w,m));
    if(!r.safe)validate(w,r,m);
  }
});

test("Se comprueban el mínimo, todas las posiciones, las últimas 25 y la cota alta",()=>{
  for(const w of [known.positive,[2307,443523,3,1146],known.positive.map(v=>9000*v)]){
    assert.deepEqual(check(w),{safe:true,trials:654080});
  }
  for(const w of [known.negative,[4294967295,1,11222,453],[1,2,3,4],[0,0,0,0],
                   [255,255,333,777],...known.last.map(v=>v.weights)]){
    for(let k=0;k<4;k++){
      const y=w.slice(k).concat(w.slice(0,k));
      validate(y,check(y),255);
    }
  }
  assert.deepEqual(check(known.negative).common,known.common);
});

test("Entradas mal formadas no pasan por máscaras válidas",()=>{
  for(const x of [-1,4294967296,1.2,Infinity,NaN,"3",true,null])
    assert.throws(()=>check([x,4,8,16]),RangeError);
  assert.throws(()=>check(Array(4)),RangeError);
  assert.throws(()=>check([2,4]),RangeError);
  assert.throws(()=>check([3,8,10,30],256),RangeError);
});
