"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {simulate} = require("../web/ask-core.js");
const {lab, colorTest, packetChoice, masks, order, table} = require("../web/rates-core.js");
const calibration = require("../results/windows/rates/calibration.json");

test("la calibración y los 169 vectores permanecen fijos", () => {
  assert.deepEqual(order,calibration.order);
  assert.equal(table.length,169);
  assert.equal(new Set(table.map(x=>x.join(","))).size,169);
  for(const row of table)assert.equal(row.reduce((a,b)=>a+b),0);
});

test("paquetes de 16 decisiones en 65 536 combinaciones", () => {
  const cost = Int32Array.from({length:16},(_,i)=>15-i);
  const allowed=new Set(masks);
  let intact=0;
  for(let original=0; original<65536; original++) {
    const index=packetChoice(original,cost);
    for(const error of [-1,0,1]) {
      const sent=3*index+1+error;
      assert.ok(sent>=0&&sent<=65534);
      assert.equal(Math.floor(sent/3),index);
    }
    const out=masks[index];
    if(allowed.has(original)) {
      assert.equal(original,out);intact++;
    } else {
      assert.equal(out & original,out);
      let best=-1;
      for(let i=15; i>=0; i--) {
        const v=1<<i;
        if((original & v)&&allowed.has(original-v)){best=original-v;break;}
      }
      assert.equal(out,best);
    }
  }
  assert.equal(intact,21845);
});

test("una pista de brillo no diferencia diagonales cromáticas", () => {
  const a=colorTest(false), b=colorTest(true), s=simulate(a,256,870341), t=simulate(b,256,870341);
  assert.notDeepEqual(a,b);
  assert.deepEqual(s.received,t.received);
  const x=lab(a,s),y=lab(b,t);
  const first=x.trial("none").rgb;
  for(const f of ["field","group","sparse"]) {
    assert.deepEqual(first,x.trial(f,9).rgb);
    assert.deepEqual(first,y.trial(f,9).rgb);
  }
  assert.ok(x.trial("fixed").mse < x.trial("field",9).mse);
});

test("equivalencias, costes y límites del medidor",()=>{
  let state=13;
  const rgb=Uint8Array.from({length:256*256*3},()=>{
    state=(Math.imul(state,1664525)+1013904223)>>>0;
    return state>>>24;
  });
  const x=lab(rgb,simulate(rgb,256,870341));
  for(const spec of calibration.costs) {
    const bits=spec.family==="fixed"?0:spec.b;
    const result=x.trial(spec.family,bits);
    assert.equal(spec.payload_bits,result.extra);
    assert.equal(spec.bytes_extra,result.bytes);
    assert.equal(result.reserve,spec.transmitted_reserve);
    assert.ok(result.mse<=x.trial("none").mse);
  }
  assert.deepEqual(x.trial("field",9).rgb,x.trial("group",9).rgb);
  assert.deepEqual(x.trial("sparse",9).rgb,x.trial("group",9).rgb);
  assert.deepEqual(x.trial("field",2).rgb,x.trial("none").rgb);
  assert.deepEqual(x.trial("ideal",1).rgb,x.trial("field",3).rgb);
  assert.ok(x.trial("ideal",1).mse<=x.trial("packet",1).mse);
  assert.throws(()=>x.trial("field",1),RangeError);
  assert.throws(()=>x.trial("ideal",2),RangeError);
  assert.throws(()=>x.trial("packet",2),RangeError);
  assert.throws(()=>x.trial("sparse",-1),RangeError);
  assert.throws(()=>x.trial("none",1.5),RangeError);
});
