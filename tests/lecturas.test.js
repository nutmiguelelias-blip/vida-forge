"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const J = require("../web/lecturas-core.js");
const GPU = require("../results/census/joint.json").report;

test("Coinciden las 81 sondas de la T4, incluidas las dos esquinas del alfabeto", () => {
  assert.equal(J.size, 38654705664);
  assert.equal(J.W, 33554176);
  assert.equal(Object.keys(GPU.probes).length, 9);
  for (const [original, codes] of Object.entries(GPU.probes)) {
    const x = [0,1,2,3].map(b => (Number(original) >>> (8*b)) & 255);
    assert.equal(codes.length,9);
    codes.forEach((packed,k) => {
      const pair = J.measure(x,Math.floor(k/3)-1,k%3-1);
      assert.equal(J.pack(...pair),packed);
      assert.deepEqual(J.unpack(packed),pair);
      assert.deepEqual(J.recover(...pair),x);
    });
  }
});

test("Cada clave de la muestra devuelve las medidas y estas devuelven la misma clave", () => {
  for (let i=0;i<1024;i++) {
    const p = (i * 36235431 + i*i*173) % J.size;
    const [s,y] = J.unpack(p);
    const x = J.recover(s,y);
    const [ss,yy] = J.measure(x,0,0);
    assert.ok(Math.abs(ss-s)<=1 && Math.abs(yy-y)<=1);
    assert.equal(J.pack(s,y),p);
  }
  assert.throws(()=>J.unpack(J.size),RangeError);
  assert.throws(()=>J.unpack(-1),RangeError);
  assert.throws(()=>J.pack(-1,3),RangeError);
  assert.throws(()=>J.pack(0,-2),RangeError);
  assert.throws(()=>J.measure([1,2,3,4],2,0),RangeError);
});
