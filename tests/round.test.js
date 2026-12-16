"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const lab = require("../web/round-core.js");

test("El ejemplo de seis niveles necesita llegar al extremo superior", () => {
  const a = lab.plan([2,2,2,2],14,5);
  const rows = lab.truths(5,14);
  assert.equal(rows.length,240);
  assert.deepEqual(a.common,[3,3,3,3]);
  assert.deepEqual(a.balanced,[4,3,3,3]);
  assert.deepEqual(a.prudent,[3,4,4,4]);
  assert.equal(lab.assess(a.p,a.balanced,rows).hi,1);
  assert.equal(lab.assess(a.p,a.forced,rows).hi,-1);
  assert.equal(a.cap,-1);
  assert.equal(a.free,-6);
  assert.equal(a.cost,5);
});

test("Lecturas de 18 y de 0, con 256 niveles", () => {
  const a = lab.plan([4,4,4,4],18,255);
  const x = lab.truths(255,18);
  assert.equal(x.length,4010);
  assert.equal(lab.assess(a.p,a.forced,x).worse,2315);
  assert.equal(a.cap,9);
  assert.deepEqual(a.prudent,a.p);
  const z = lab.plan(a.p,0,255);
  assert.equal(z.cap,-56);
  assert.equal(lab.assess(z.p,z.forced,lab.truths(255,0)).hi,-56);
});

test("El lector de navegador coincide con la enumeración independiente", () => {
  for (const m of [1,2,3]) {
    const all = [];
    for (let i=0; i<(m+1)**4; i++)
      all.push([3,2,1,0].map(k=>Math.floor(i/(m+1)**k)%(m+1)));
    for (let y=-1; y<=4*m+1; y++) {
      const xs = all.filter(x => lab.compatible(x,y));
      assert.equal(xs.length,lab.truths(m,y).length);
      for (const p of all) {
        const a=lab.plan(p,y,m);
        const brute=Math.min(...xs.map(q=>lab.assess(p,q,xs).hi));
        assert.equal(brute,a.cap);
        assert.equal(lab.assess(p,a.forced,xs).hi,brute);
        assert.equal(lab.compatible(a.prudent,y),brute<=0);
        assert.ok(lab.assess(p,a.prudent,xs).hi<=0);
        assert.equal(lab.assess(p,a.common,xs).hi,a.free);
        assert.equal(lab.compatible(a.balanced,y),true);
      }
    }
  }
});

test("No hay saturación de sumas ni enumeraciones accidentales de millones de estados", () => {
  const p = [200,100,255,0];
  assert.deepEqual(lab.plan(p,1021,255).forced,[255,255,255,255]);
  assert.deepEqual(lab.plan(p,-1,255).forced,[0,0,0,0]);
  assert.throws(()=>lab.plan([0,0,0,0.1],0,5));
  assert.throws(()=>lab.plan(p,1022,255));
  assert.throws(()=>lab.truths(255,510));
});
