/* Dos campos recibidos -> archivo -> dos campos originales. Todo en enteros. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Joint = factory();
})(globalThis, function () {
  "use strict";
  // Inclusión y exclusión. Los productos intermedios son menores que 2^53.
  const choose = (n, k) => {
    if (n < k) return 0;
    let c = 1;
    for (let i = 1; i <= k; ++i) c = c * (n - i + 1) / i;
    return c;
  };
  const F = (d, s) => {
    if (s < 0) return 0;
    if (s >= 255 * d) return 256 ** d;
    let total = 0;
    for (let i = 0; i <= d && 256 * i <= s; ++i)
      total += (-1) ** i * choose(d, i) * choose(s - 256 * i + d, d);
    return total;
  };
  const prefix = y => F(4, y - 2) + F(4, y - 1) + F(4, y);
  const W = F(4, 511) - F(4, 508);
  const size = 9 * 256 ** 4;
  const modulo = k => ((k % W) + W) % W;
  const valid = (n, lo, hi) => Number.isSafeInteger(n) && lo <= n && n <= hi;
  function measure(x, a, b) {
    if (x.length !== 4 || !Array.from(x).every(i => valid(i, 0, 255)) ||
        !valid(a, -1, 1) || !valid(b, -1, 1)) throw RangeError("input");
    const s = x[0] + x[1] + x[2] + x[3];
    let rank = F(4, s - 1), left = s;
    for (let i = 0; i < 3; ++i) {
      const rest = left - x[i];
      rank += F(3 - i, left) - F(3 - i, rest);
      left = rest;
    }
    return [s + a, 3 * (rank % W) + b];
  }
  function pack(y, z) {
    if (!valid(y, -1, 1021) || !valid(z, -1, 3 * W - 2)) throw RangeError("sensor");
    const low = F(4, y - 2);
    const offset = modulo(Math.floor((z + 1) / 3) - low);
    if (low + offset >= F(4, y + 1)) throw RangeError("gap");
    return 3 * (prefix(y) + offset) + ((z + 1) % 3);
  }
  function unpack(code) {
    if (!valid(code, 0, size - 1)) throw RangeError("code");
    const group = Math.floor(code / 3);
    let lo = -1, hi = 1022;
    while (hi - lo > 1) {
      const m = Math.floor((lo + hi) / 2);
      if (prefix(m) <= group) lo = m;
      else hi = m;
    }
    const rank = F(4, lo - 2) + group - prefix(lo);
    return [lo, 3 * (rank % W) + (code % 3) - 1];
  }
  function recover(y, z) {
    pack(y, z); // Comprobar la compatibilidad antes de invertir.
    const low = F(4, y - 2);
    let rank = low + modulo(Math.floor((z + 1) / 3) - low);
    let sum = y - 1;
    while (F(4, sum) <= rank) sum++;
    rank -= F(4, sum - 1);
    const x = [];
    for (let p = 3; p > 0; --p) {
      let v = 0;
      // La lista se ordena por la suma y luego por los valores de los píxeles.
      while (v < 255 && F(p, sum) - F(p, sum - v - 1) <= rank) v++;
      rank -= F(p, sum) - F(p, sum - v);
      x.push(v);
      sum -= v;
    }
    return [...x, sum];
  }
  return Object.freeze({ measure, pack, unpack, recover, size, W });
});
