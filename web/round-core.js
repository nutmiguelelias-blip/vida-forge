"use strict";
// Para cada canal trabajamos con cuatro números de 0 a M y la suma con error ±1.
const RoundLab = (() => {
  function sum(p) { return p.reduce((s, v) => s + v, 0); }
  function compatible(p, y) { return Math.abs(sum(p) - y) <= 1; }
  function validate(p, y, m) {
    if (!Number.isInteger(m) || m < 1 || m > 255 ||
        !Number.isInteger(y) || y < -1 || y > 4 * m + 1 ||
        !Array.isArray(p) || p.length !== 4 ||
        p.some(x => !Number.isInteger(x) || x < 0 || x > m)) {
      throw new RangeError("Se necesitan cuatro enteros dentro de la escala y una lectura válida.");
    }
  }
  function plan(p, y, m) {
    validate(p, y, m);
    const reflect = sum(p) > y + 1;
    const turn = v => reflect ? m - v : v;
    const b = p.map(turn);
    const x = reflect ? 4 * m - y : y;
    const goal = Math.max(x - 1, sum(b));
    const move = k => b.map(t => Math.min(m, t + k));
    let k = 0;
    while (k < m && sum(move(k + 1)) <= goal) k += 1;
    const a = move(k);
    const left = goal - sum(a);
    const active = [0, 1, 2, 3].filter(i => a[i] < m);
    const order = active.slice().sort((i, j) => b[i] - b[j] || i - j);
    const balanced = a.map((v, i) => v + (order.indexOf(i) >= 0 && order.indexOf(i) < left ? 1 : 0));
    const step = k + (left > 0 && 2 * left >= active.length ? 1 : 0);
    const common = move(step);
    const energy = sum(common.map((v, i) => (v - b[i]) ** 2));
    // En JavaScript -0 y +0 pueden distinguirse al comparar resultados exactos.
    const raw = 2 * step * (sum(common) - goal) - energy;
    const free = raw === 0 ? 0 : raw;
    const dark = Math.min(...common);
    const light = m - Math.max(...common);
    const margin = Math.min(dark, light);
    const gap = !compatible(common, x);
    const cost = gap ? 1 + 2 * margin : 0;
    const cap = free + cost;
    const addOne = dark <= light;
    const index = common.indexOf(addOne ? dark : m - light);
    const forced = common.map((v, j) => v + (gap && (addOne === (j === index)) ? 1 : 0));
    const prudent = cap <= 0 ? forced : common;
    return {p:p.slice(), y, m, balanced:balanced.map(turn), common:common.map(turn),
      forced:forced.map(turn), prudent:prudent.map(turn), reflect, margin, gap, free, cost,
      cap, feasible:cap <= 0, addOne};
  }

  function truths(m, y) {
    validate([0, 0, 0, 0], y, m);
    // El recorrido completo es didáctico. Evitamos ventanas enormes al mover la suma.
    if (m > 8 && Math.min(y, 4 * m - y) > 20) throw new RangeError("Ventana demasiado grande");
    const out = [];
    for (let s = Math.max(0, y - 1); s <= Math.min(4 * m, y + 1); s++) {
      for (let a = Math.max(0, s - 3*m); a <= Math.min(m, s); a++) {
        for (let b = Math.max(0, s - a - 2*m); b <= Math.min(m, s - a); b++) {
          const left = s - a - b;
          for (let c = Math.max(0, left - m); c <= Math.min(m, left); c++) {
            out.push([a, b, c, left - c]);
          }
        }
      }
    }
    return out;
  }

  function loss(p, x) {
    let total = 0;
    for (let i = 0; i < 4; i++) total += (p[i] - x[i]) ** 2;
    return total;
  }
  function assess(p, q, list) {
    let hi = -Infinity, lo = Infinity, worse = 0, tie = 0, index = -1;
    for (let i = 0; i < list.length; i++) {
      const diff = loss(q, list[i]) - loss(p, list[i]);
      if (diff > hi) { hi = diff; index = i; }
      if (diff < lo) lo = diff;
      if (diff > 0) worse += 1;
      if (diff === 0) tie += 1;
    }
    return {hi, lo, worse, tie, index};
  }
  return {sum, compatible, plan, truths, loss, assess};
})();
if (typeof module !== "undefined") module.exports = RoundLab;
