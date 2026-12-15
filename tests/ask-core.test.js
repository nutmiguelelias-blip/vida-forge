const test = require("node:test");
const assert = require("node:assert/strict");
const { simulate } = require("../web/ask-core.js");
const policies = ["random", "volume", "edge", "edge_volume", "minimax", "spread"];

function image(side) {
  let x = 37;
  return Uint8Array.from({ length: side * side * 3 }, () => {
    x = (Math.imul(1664525, x) + 1013904223) >>> 0;
    return x >>> 24;
  });
}

test("rechaza tipos, lados, semillas, políticas y presupuestos inválidos", () => {
  const rgb = image(2);
  for (const side of [0, 3, 514, 2.5, "2", NaN]) assert.throws(() => simulate(rgb, side, 1));
  for (const seed of [-1, 1.2, 2 ** 32, Infinity, undefined, "0"]) assert.throws(() => simulate(rgb, 2, seed));
  for (const bad of [null, [], new Int8Array(12), new Uint8Array(13)]) assert.throws(() => simulate(bad, 2, 1));
  const { ask } = simulate(rgb, 2, 0xffffffff);
  for (const k of [-1, 2, 0.5, "1", NaN]) assert.throws(() => ask("random", k));
  for (const name of ["__proto__", "constructor", "x", null]) assert.throws(() => ask(name, 0));
});

test("dos diagonales indistinguibles producen el mismo plan para cada presupuesto", () => {
  const a = new Uint8Array(6 * 6 * 3);
  for (let i = 0; i < 36; i++) a.fill((i + Math.floor(i / 6)) % 2 * 255, i * 3, i * 3 + 3);
  const b = a.map(v => 255 - v);
  const left = simulate(a, 6, 77), right = simulate(b, 6, 77);
  assert.deepEqual(left.received, right.received);
  assert.deepEqual(left.initial, right.initial);
  assert.deepEqual(left.maps, right.maps);
  for (const p of policies) {
    for (let k = 0; k <= 9; k++) {
      const l = left.ask(p, k), r = right.ask(p, k);
      assert.deepEqual(l.mask, r.mask);
      assert.equal(l.mask.reduce((x, y) => x + y), k);
      assert.equal(l.bits, 270 + (k ? 9 + 81 * k : 0));
      assert.equal(l.exact, k);
      assert.equal(l.worst, r.worst);
      for (let i = 0; i < 36; i++) {
        const block = Math.floor(i / 12) * 3 + Math.floor(i % 6 / 2);
        for (let c = 0; c < 3; c++) {
          const j = 3 * i + c;
          assert.equal(l.rgb[j], l.mask[block] ? a[j] : left.initial[j]);
          assert.equal(r.rgb[j], l.mask[block] ? b[j] : right.initial[j]);
        }
      }
    }
  }
});

test("extremos sin saturación, ventana central y riesgo en sumas extremas", () => {
  const observed = new Set();
  for (let seed = 0; seed < 40; seed++) {
    for (const value of [0, 255]) {
      const rgb = new Uint8Array(12).fill(value);
      const sim = simulate(rgb, 2, seed);
      for (const y of sim.received) observed.add(y);
      assert.equal(sim.maps.edge[0], 0);
      assert.equal(sim.maps.minimax[0], sim.received.reduce((s, y) => s + (1 + (value ? 1020 - y : y)) ** 2, 0) / 12);
      assert.deepEqual(sim.ask("minimax", 1).rgb, rgb);
      assert.equal(sim.ask("volume", 0).exact, 1);
    }
  }
  assert.deepEqual([...observed].sort((a,b) => a-b), [-1, 0, 1, 1019, 1020, 1021]);
  const a = new Uint8Array(12).fill(255, 6);
  const sim = simulate(a, 2, 0);
  const centered = a.slice();
  for (let c = 0; c < 3; c++) {
    if (sim.received[c] > 510) centered[c + 6]--;
    if (sim.received[c] < 510) centered[c]++;
  }
  const result = simulate(centered, 2, 0);
  assert.equal(result.maps.volume[0], 3 * Math.log2(33554176));
  assert.equal(result.maps.minimax[0], (128 ** 2 + 127 ** 2) / 2);
  assert.deepEqual(result.ask("edge", 1).rgb, centered);
});

test("métricas y prioridades coinciden con las lecturas y se aíslan de cambios externos", () => {
  const rgb = image(12), backup = rgb.slice();
  const sim = simulate(rgb, 12, 273);
  const control = simulate(backup, 12, 273);
  assert.deepEqual(rgb, backup);
  assert.deepEqual(sim.received, control.received);
  assert.notDeepEqual(sim.received, simulate(rgb, 12, 274).received);
  for (const [p, map] of Object.entries(sim.maps)) {
    assert.ok(map instanceof Float64Array);
    const result = sim.ask(p, 7);
    const selected = map.filter((_, i) => result.mask[i]);
    const rest = map.filter((_, i) => !result.mask[i]);
    assert.ok(Math.min(...selected) >= Math.max(...rest));
    const mse = result.rgb.reduce((s, v, i) => s + (v - rgb[i]) ** 2, 0) / rgb.length;
    assert.equal(result.mse, mse);
    assert.ok(mse <= result.worst);
    assert.equal(result.worst, sim.maps.minimax.reduce((s,v,i) => s + (result.mask[i] ? 0 : v), 0) / 36);
    result.mask.fill(0);
    result.rgb.fill(0);
  }
  rgb.fill(0);
  sim.received.fill(-1);
  sim.initial.fill(0);
  for (const map of Object.values(sim.maps)) map.fill(0);
  for (const p of policies) assert.deepEqual(sim.ask(p, 7), control.ask(p, 7));
});

test("inversión completa en el lado máximo, con ruido en ambos campos", () => {
  const rgb = image(512);
  const sim = simulate(rgb, 512, 0xffffffff);
  const result = sim.ask("spread", 65536);
  assert.equal(result.bits, 112 * 65536);
  assert.equal(result.exact, 65536);
  assert.equal(result.mse, 0);
  assert.equal(result.worst, 0);
  assert.deepEqual(result.rgb, rgb);
});

test("en navegador se registra VIDAAsk sin dependencias", () => {
  const vm = require("node:vm"), fs = require("node:fs");
  const context = vm.createContext({});
  vm.runInContext(fs.readFileSync(require.resolve("../web/ask-core.js"), "utf8"), context);
  assert.equal(vm.runInContext("VIDAAsk.simulate(new Uint8Array(12), 2, 0).ask('spread',0).bits", context), 30);
});
