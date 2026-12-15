(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.VIDAAsk = factory();
})(globalThis, function () {
  "use strict";

  // Acumulados por suma de 1 a 4 bytes. Float64 conserva exactamente
  // el último valor (2^32), que desbordaría un Uint32.
  const cdf = [[1]];
  let counts = [1];
  for (let p = 1; p <= 4; p++) {
    const next = new Float64Array(255 * p + 1);
    const total = new Float64Array(next.length);
    let window = 0;
    for (let s = 0; s < next.length; s++) {
      window += (counts[s] || 0) - (counts[s - 256] || 0);
      next[s] = window;
      total[s] = (total[s - 1] || 0) + window;
    }
    counts = next;
    cdf.push(total);
  }
  function at(p, s) {
    return s < 0 ? 0 : cdf[p][Math.min(s, 255 * p)];
  }
  const W = at(4, 511) - at(4, 508); // 33 554 176 índices por vuelta.

  // Se ordena por suma y después por los cuatro bytes en orden de lectura.
  function rank(x, sum) {
    let index = at(4, sum - 1);
    for (let p = 3; p > 0; p--) {
      const rest = sum - x[3 - p];
      index += at(p, sum) - at(p, rest);
      sum = rest;
    }
    return index;
  }

  function firstAtLeast(p, value) {
    let lo = 0, hi = 255 * p;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (cdf[p][mid] < value) lo = mid + 1;
      else hi = mid;
    }
    return lo;
  }

  function recover(y, auxiliary) {
    const lo = at(4, y - 2);
    const code = Math.floor((auxiliary + 1) / 3);
    const index = lo + (code - lo % W + W) % W;
    if (index >= at(4, y + 1)) throw new Error("Lecturas incompatibles");
    let sum = firstAtLeast(4, index + 1);
    let residual = index - at(4, sum - 1);
    const x = [];
    for (let p = 3; p > 0; p--) {
      const rest = firstAtLeast(p, at(p, sum) - residual);
      x.push(sum - rest);
      residual -= at(p, sum) - at(p, rest);
      sum = rest;
    }
    x.push(sum);
    return x;
  }

  // Mezcla entera de MurmurHash3. Cada flujo tiene su propia secuencia de
  // contadores. Simulación reproducible, sin uso criptográfico.
  function stream(seed, id) {
    let counter = seed ^ id;
    return function () {
      counter = (counter + 0x9e3779b9) >>> 0;
      let x = Math.imul(counter ^ (counter >>> 16), 0x85ebca6b);
      x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35);
      return (x ^ (x >>> 16)) >>> 0;
    };
  }
  function noise(rng) {
    let u;
    do { u = rng(); } while (u === 0xffffffff);
    return (u % 3) - 1;
  }

  // Para una propuesta constante y suma fija, concentrar los valores en
  // tantos 255 como sea posible maximiza la suma de cuadrados.
  function worstSSE(y, mean) {
    let best = 0;
    for (let s = Math.max(0, y - 1); s <= Math.min(1020, y + 1); s++) {
      const squares = Math.floor(s / 255) * 255 ** 2 + (s % 255) ** 2;
      best = Math.max(best, squares - 2 * mean * s + 4 * mean ** 2);
    }
    return best;
  }

  // La política solo ve las sumas perturbadas, la cuadrícula y la semilla.
  function priorities(received, width, seed) {
    const n = width * width;
    const volume = new Float64Array(n), edge = new Float64Array(n);
    const edge_volume = new Float64Array(n), minimax = new Float64Array(n);
    const random = new Uint32Array(n), tie = new Uint32Array(n);
    const draw = stream(seed, 3), breakTie = stream(seed, 4);
    for (let b = 0; b < n; b++) {
      const row = Math.floor(b / width), col = b % width;
      const neighbors = [col ? b - 1 : b, col + 1 < width ? b + 1 : b,
        row ? b - width : b, row + 1 < width ? b + width : b];
      for (let c = 0; c < 3; c++) {
        const y = received[3 * b + c];
        volume[b] += Math.log2(at(4, y + 1) - at(4, y - 2));
        minimax[b] += worstSSE(y, Math.round(y / 4));
        for (const j of neighbors) edge[b] += (y - received[3 * j + c]) ** 2;
      }
      edge[b] /= 16 * 3 * 4; // medias de bloque, tres canales, cuatro vecinos
      edge_volume[b] = edge[b] * (volume[b] / (3 * Math.log2(W)));
      minimax[b] /= 12;
      random[b] = draw();
      tie[b] = breakTie();
    }
    const maps = { volume, edge, edge_volume, minimax };
    const order = new Map();
    for (const [name, score] of Object.entries({ ...maps, random })) {
      const ids = Uint32Array.from({ length: n }, (_, i) => i);
      ids.sort((a, b) => score[b] - score[a] || tie[a] - tie[b] || a - b);
      order.set(name, ids);
    }
    const start = stream(seed, 5)() % n;
    function select(policy, k) {
      if (!Number.isInteger(k) || k < 0 || k > n) throw new RangeError("Presupuesto inválido");
      if (policy !== "spread" && !order.has(policy)) throw new RangeError("Política desconocida");
      const mask = new Uint8Array(n);
      const ids = order.get(policy);
      for (let i = 0; i < k; i++) {
        const b = ids ? ids[i] : (start + Math.floor(i * n / k)) % n;
        mask[b] = 1;
      }
      return mask;
    }
    return { maps, select };
  }

  function simulate(rgb, side, seed) {
    if (!Number.isInteger(side) || side < 2 || side > 512 || side % 2)
      throw new RangeError("Lado par entre 2 y 512");
    if (!(rgb instanceof Uint8Array) || rgb.length !== side * side * 3)
      throw new TypeError("Se requiere un Uint8Array RGB8 del tamaño indicado");
    if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff)
      throw new RangeError("Semilla uint32 inválida");

    const original = new Uint8Array(rgb);
    const width = side / 2, n = width * width;
    const received = new Int32Array(n * 3), auxiliary = new Int32Array(n * 3);
    const initial = new Uint8Array(rgb.length);
    const offsets = [0, 3, side * 3, side * 3 + 3];
    const base = b => 6 * (Math.floor(b / width) * side + b % width);
    const primaryNoise = stream(seed, 1), extraNoise = stream(seed, 2);
    for (let b = 0; b < n; b++) {
      for (let c = 0; c < 3; c++) {
        const i = base(b) + c, j = 3 * b + c;
        const x = offsets.map(d => original[i + d]);
        const sum = x[0] + x[1] + x[2] + x[3];
        received[j] = sum + noise(primaryNoise);
        auxiliary[j] = 3 * (rank(x, sum) % W) + noise(extraNoise);
        // Empates hacia arriba. No proyectamos la propuesta a la banda.
        for (const d of offsets) initial[i + d] = Math.round(received[j] / 4);
      }
    }
    const { maps, select } = priorities(received, width, seed);
    function ask(policy, k) {
      const mask = select(policy, k);
      const output = initial.slice();
      let worst = 0;
      for (let b = 0; b < n; b++) {
        if (!mask[b]) {
          worst += maps.minimax[b];
          continue;
        }
        for (let c = 0; c < 3; c++) {
          const j = b * 3 + c, i = base(b) + c;
          const x = recover(received[j], auxiliary[j]);
          for (let t = 0; t < 4; t++) output[i + offsets[t]] = x[t];
        }
      }
      // Solo ahora se compara con la verdad reservada.
      let sse = 0, exact = 0;
      for (let b = 0; b < n; b++) {
        const before = sse;
        for (const d of offsets) {
          const i = base(b) + d;
          for (let c = 0; c < 3; c++) sse += (original[i + c] - output[i + c]) ** 2;
        }
        if (sse === before) exact++;
      }
      // Coste lógico fijo, sin cabeceras ni relleno de bytes.
      const bits = 30 * n + (k ? n + 81 * k : 0);
      return { rgb: output, mask, bits, mse: sse / output.length, worst: worst / n, exact };
    }
    const copies = Object.fromEntries(Object.entries(maps).map(([k, v]) => [k, v.slice()]));
    return { side, received: received.slice(), initial: initial.slice(), maps: copies, ask };
  }

  return { simulate };
});
