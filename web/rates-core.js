/* Simulación local de G32 en la rama de media proyectada. Sin pesos ni red. */
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.VIDARates = factory();
})(globalThis, function () {
  "use strict";
  const N = 16384, SIDE = 256, OFF = [0, 3, SIDE * 3, SIDE * 3 + 3];
  const pos = i => (i & 127) * 6 + (i >> 7) * 1536;
  // Orden de results/windows/rates/calibration.json, obtenido solo en siete escenas de desarrollo.
  const order = [0,100,83,89,94,34,74,28,72,80,76,86,62,69,97,103,51,45,56,58,115,109,126,60,120,54,68,57,63,70,39,78,40,59,55,61,53,77,2,71,25,75,79,98,67,73,31,64,87,37,42,91,48,102,96,81,92,35,50,93,27,52,95,46,82,33,88,8,29,44,101,19,85,90,84,65,99,104,66,162,158,106,157,41,129,161,36,49,47,112,43,30,32,38,123,3,26,4,24,20,9,18,1,11,7,160,22,16,159,5,117,152,23,6,12,21,10,17,15,116,118,14,13,127,141,113,121,105,107,108,110,111,114,119,122,124,125,128,130,131,132,133,134,135,136,137,138,139,140,142,143,144,145,146,147,148,149,150,151,153,154,155,156,163,164,165,166,167,168];
  const table = [[0,0,0,0]];
  for (const k of [2,5,11,23,47,95,1,128]) {
    for (const a of [-1,0,1]) for (const b of [-1,0,1]) for (const c of [-1,0,1]) {
      if (!a && !b && !c) continue;
      if ((k === 1 || k === 128) && Math.abs(a)+Math.abs(b)+Math.abs(c) !== 1) continue;
      table.push([(a+b+c)*k,(-a+b-c)*k,(a-b-c)*k,(-a-b+c)*k]);
    }
  }
  const norm = table.map(v => 3*v.reduce((s,x) => s+x*x, 0));
  const seq = Uint16Array.from({length:N}, (_,i) => {
    let x = 0, y = 0;
    for (let j=0; j<7; j++) {
      x = 2*x + ((i >> (2*j)) & 1);
      y = 2*y + ((i >> (2*j+1)) & 1);
    }
    return ((y+73)%128)*128 + (x+37)%128;
  });
  const masks = [], index = new Int32Array(65536).fill(-1);
  for (let h=0; h<1024; h++) {
    for (const s of [0,32,3,12,20,24,37,42,50,25,1,2,15,60,23,33,59,22,6,63,31]) masks.push(h*64+s);
  }
  for (let h=0; h<341; h++) masks.push(h*64+47);
  for (let i=0; i<masks.length; i++) index[masks[i]]=i;

  const clip = x => Math.max(0, Math.min(255, x));
  // La misma proyección y desempate estable que en window_policy.constrain.
  // El mapa solo depende de la suma observada y el índice público del patrón.
  const lookup = new Uint8Array(1023*169*4), seen = new Uint8Array(1023*169);
  function project(y, id) {
    const code = (y+1)*169 + id, start = 4*code;
    if (seen[code]) return start;
    if (!Number.isInteger(y) || y < -1 || y > 1021 || !table[id]) throw Error("Lectura inválida");
    let mean = clip(y/4);
    const integer = Math.floor(mean);
    mean = mean-integer === .5 ? integer + (integer & 1) : Math.round(mean);
    const p = table[id].map(d => clip(mean+d));
    let sum = p[0]+p[1]+p[2]+p[3];
    const target = Math.min(y+1, Math.max(y-1, sum));
    for (let step=0; step<4; step++) {
      const r = target-sum;
      if (!r) break;
      let n = 0;
      for (const v of p) if (r>0 ? v<255 : v>0) n++;
      for (let t=0; t<4; t++) if (r>0 ? p[t]<255 : p[t]>0) p[t] = clip(p[t]+r/n);
      sum = p[0]+p[1]+p[2]+p[3];
    }
    const floor = p.map(Math.floor);
    const rest = target-floor[0]-floor[1]-floor[2]-floor[3];
    const top = [0,1,2,3].sort((a,b) => (p[b]-floor[b])-(p[a]-floor[a]) || a-b);
    for (let i=0; i<rest; i++) floor[top[i]]++;
    lookup.set(floor, start);
    seen[code]=1;
    return start;
  }

  function transmit(j, width, i, seed) {
    // Un solo error entero por campo. La división recupera la etiqueta.
    let x = Math.imul((seed ^ i) >>> 0, 0x9e3779b1);
    x ^= x >>> 16;
    const noise = (x>>>0)%3-1;
    const z = 3*j+1+noise;
    if (z<0 || z>=2**width || 3*j+2>=2**width) throw RangeError("No cabe el índice");
    return Math.floor(z/3);
  }

  // Para un código fijo, cada color depende solo del error de su suma.
  function worst(rgb, block, id) {
    let total = 0;
    for (let c=0; c<3; c++) {
      const j = pos(block)+c;
      const sum = rgb[j]+rgb[j+3]+rgb[j+768]+rgb[j+771];
      let channel = -Infinity;
      for (let y=sum-1; y<=sum+1; y++) {
        const x = project(y, 0), z = project(y, id);
        let delta=0;
        for (let u=0; u<4; u++) {
          const value = rgb[j+OFF[u]];
          delta += (lookup[z+u]-value)**2 - (lookup[x+u]-value)**2;
        }
        channel = Math.max(channel, delta);
      }
      total += channel;
    }
    return total;
  }

  function encoder(rgb) {
    const cache = new Map();
    return function options(size) {
      if (cache.has(size)) return cache.get(size);
      const allowed = order.slice(0, size).sort((a,b)=>a-b);
      const labels = new Uint8Array(N), gain = new Int32Array(N);
      const values = [0,0,0,0];
      for (let b=0; b<N; b++) {
        for (let t=0; t<4; t++) {
          const j = pos(b)+OFF[t];
          values[t]=rgb[j]+rgb[j+1]+rgb[j+2];
        }
        let winner=0, best=0;
        for (const k of allowed) {
          const v=table[k];
          const score = 2*(values[0]*v[0]+values[1]*v[1]+values[2]*v[2]+values[3]*v[3])-norm[k];
          if (score>best) { best=score; winner=k; }
        }
        if (winner) {
          const risk = worst(rgb, b, winner);
          if (risk<=0) { labels[b]=winner; gain[b]=-risk; }
        }
      }
      const ids = new Uint8Array(169);
      allowed.forEach((id,k)=>{ids[id]=k;});
      const result = {labels,gain,allowed,ids};
      cache.set(size,result);
      return result;
    };
  }

  function packetChoice(mask, benefit) {
    if (index[mask]>=0) return index[mask];
    let best=Infinity, selected=-1;
    for (let j=0; j<16; j++) {
      if (!(mask & (1<<j))) continue;
      const target = index[mask ^ (1<<j)];
      if (target>=0 && benefit[j]<best) {
        best=benefit[j]; selected=target;
      }
    }
    if (selected<0) throw Error("Sin vecino de un borrado");
    return selected;
  }

  function encode(options, family, bits, seed) {
    const labels = new Uint8Array(N);
    let count = N, width=bits, dropped=0;
    if (family==="field") {
      if (bits===1) throw RangeError("No existe el campo");
      const opt=options(Math.min(169,Math.floor(2**bits/3)));
      for (let b=0; b<N; b++) labels[b] = opt.allowed[transmit(opt.ids[opt.labels[b]],bits,b,seed)];
    } else if (family==="sparse") {
      const opt=options(169);
      count=Math.floor(N*bits/9); width=9;
      for (let i=0; i<count; i++) {
        const b=seq[i];
        labels[b]=transmit(opt.labels[b],9,i,seed);
      }
    } else if (family==="group") {
      count=Math.floor(N*bits/9); width=9;
      const q=Math.floor(N/count), r=N%count;
      let start=0;
      for (let i=0; i<count; i++) {
        const g=q+Number(i<r), m=Math.floor(168/g);
        const opt=options(m+1);
        let sent=0, best=-1;
        for (let j=0; j<g; j++) {
          const b=seq[start+j], label=opt.labels[b];
          if (label && opt.gain[b]>best) {sent=j*m+opt.ids[label]; best=opt.gain[b];}
        }
        const code=transmit(sent,9,i,seed);
        if (code) {
          const b=seq[start+Math.floor((code-1)/m)];
          labels[b]=opt.allowed[1+(code-1)%m];
        }
        start+=g;
      }
    } else if (family==="packet") {
      if (bits!==1) throw RangeError("El paquete binario consume un bit medio");
      count=N/16; width=16;
      const opt=options(2);
      for (let q=0; q<count; q++) {
        const relative = j => 16*q + ((j+q)%16);
        let request=0;
        const benefit=new Int32Array(16);
        for (let j=0; j<16; j++) {
          const b=relative(j);
          if (opt.labels[b]) request |= 1<<j;
          benefit[j]=opt.gain[b];
        }
        const answer=masks[transmit(packetChoice(request,benefit),16,q,seed)];
        if (answer!==request) dropped++;
        for (let j=0; j<16; j++) if (answer & (1<<j)) labels[relative(j)]=opt.allowed[1];
      }
    } else if (family==="ideal") {
      if (bits!==1) throw RangeError("El control binario consume un bit sin ruido");
      labels.set(options(2).labels);
    } else throw RangeError("Familia desconocida");
    return {labels, count, width, dropped};
  }

  function decoded(y, labels) {
    const out=new Uint8Array(12*N);
    for (let b=0; b<N; b++) for (let c=0; c<3; c++) {
      const j=pos(b)+c, k=project(y[3*b+c], labels[b]);
      for (let t=0; t<4; t++) out[j+OFF[t]]=lookup[k+t];
    }
    return out;
  }

  function evaluate(reference, output, base, payload, spare, dropped) {
    let sum=0, exact=0, changed=0;
    const mask=new Uint8Array(N);
    for (let b=0; b<N; b++) {
      let loss=0, old=0;
      for (let c=0; c<3; c++) for (const off of OFF) {
        const i=pos(b)+c+off;
        loss+=(reference[i]-output[i])**2;
        old+=(reference[i]-base[i])**2;
        if (output[i]!==base[i]) mask[b]=1;
      }
      if (loss>old) throw Error("El filtro rompió la cota de daño");
      changed+=mask[b];
      if (!loss) exact++;
      sum+=loss;
    }
    return {rgb:output, mse:sum/output.length, exact, changed, mask, dropped,
            extra:payload, reserve:spare, bytes:Math.ceil((payload+spare)/8)};
  }

  function lab(rgb, sensor, seed=870341) {
    if (!(rgb instanceof Uint8Array) || rgb.length!==N*12 || sensor.side!==256 ||
        sensor.received.length!==3*N) throw RangeError("Se espera una imagen RGB de 256 × 256");
    const reference=rgb.slice(), options=encoder(reference);
    const initial=decoded(sensor.received,new Uint8Array(N));
    const cache=new Map();
    function trial(family, bits=0) {
      if (!Number.isInteger(bits)||bits<0||bits>9) throw RangeError("Presupuesto incorrecto");
      if (family==="none"||family==="fixed") bits=0;
      else if (!bits) throw RangeError("Falta el presupuesto");
      const id=family+bits;
      if (cache.has(id)) return cache.get(id);
      let rep;
      if (["fixed","matched","none"].includes(family)) {
        const k=family==="fixed" ? 1638 : family==="matched" ? Math.floor(N*(bits-1)/81) : 0;
        const out=initial.slice();
        if (k) {
          const exact=sensor.ask("edge", k);
          for (let b=0; b<N; b++) if (exact.mask[b]) {
            for (const offset of OFF) for (let c=0; c<3; c++) {
              const i=pos(b)+offset+c;
              out[i]=exact.rgb[i];
            }
          }
        }
        rep=evaluate(reference,out,initial,k?N+81*k:0,0,0);
      } else {
        const msg=encode(options,family,bits,seed);
        const out=decoded(sensor.received,msg.labels);
        rep=evaluate(reference,out,initial,msg.count*msg.width,bits===9?1606:0,msg.dropped);
      }
      cache.set(id,rep);
      return rep;
    }
    return {trial};
  }

  function colorTest(swapped=false) {
    const image=new Uint8Array(12*N);
    for (let b=0; b<N; b++) for (let j=0; j<4; j++) {
      const red = (j===0||j===3)!==swapped;
      image.set(red?[200,40,120]:[40,200,120],pos(b)+OFF[j]);
    }
    return image;
  }
  return {lab, colorTest, packetChoice, masks, order, table};
});
