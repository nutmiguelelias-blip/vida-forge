/* Segunda comprobación de la zona restante. Aritmética exacta de Number
 * para estos límites. El mayor producto modular es menor que 2^32.
 * No requiere Python ni abre archivos. Ejecutar con node review/dual_check.js. */
"use strict";
const assert = require("node:assert/strict");

function inverse(p,q) {
  // p * inv = gcd(p,q) (mod q), calculado con Euclides extendido.
  let a=p,b=q,u=1,v=0;
  while(b) {
    const k=Math.floor(a/b);
    const r=a-k*b,t=u-k*v;
    a=b;b=r;u=v;v=t;
  }
  const step=q/a;
  return [a,step,(u%step+step)%step];
}

function collision(a,p,q,w,d,g,step,inv) {
  // delta = (t+B+C-d, -B, -C, d), de suma t.
  // Una colisión requiere p*B + q*C = w*d + a*t + e.
  for(let t=-2;t<=2;t++) {
    for(let e=-2;e<=2;e++) {
      if(d===0 && t===0 && e===0) continue;
      const h=w*d+a*t+e;
      if(h%g!==0)continue;
      const first=(((h/g*inv)%step)+step)%step;
      for(let B=first-step;B<=255;B+=step) {
        if(B < -255) continue;
        const C=(h-p*B)/q;
        const A=t+B+C-d;
        if(Math.abs(C)>255 || Math.abs(A)>255)continue;
        // Verificación directa de cada descarte, en coordenadas de píxel.
        if(!Number.isInteger(C) || !(A || B || C || d) || Math.abs(A-B-C+d)>2 ||
           Math.abs(a*A-(a+p)*B-(a+q)*C+(a+w)*d)>2) throw Error("Diferencia incompatible");
        return true;
      }
    }
  }
  return false;
}

function scan() {
  let pairs=0, total=0;
  const after=[0,0,0],last=[];
  for(let q=387;q<=3534;q++)for(let p=3;p<=q-3;p++){
    const [g,step,inv]=inverse(p,q);
    ++pairs;
    // Con paso corto sirve (q/g-p/g, -q/g, p/g, 0) para todo a,w.
    if(step<=255){
      assert.equal(step*p,(p/g)*q);
      assert.ok(step>p/g && step-p/g<=255);
      total+=78;
      continue;
    }
    for(let a=3;a<=14;a++){
      const count=443522-a-443508+1;
      total+=count;
      if(collision(a,p,q,0,0,g,step,inv))continue;
      after[0]+=count;
      for(let w=443508;w+a<=443522;w++){
        if(collision(a,p,q,w,1,g,step,inv))continue;
        ++after[1];
        last.push([a,a+p,a+q,a+w]);
        if(!collision(a,p,q,w,2,g,step,inv)) ++after[2];
      }
    }
  }
  return {pairs,candidates:total,after,last};
}

if(require.main===module)console.log(JSON.stringify(scan()));
module.exports={inverse,collision,scan};
