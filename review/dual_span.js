/* Segundo objetivo. Requiere la cota previa D >= 443523.
 * Verifica la suma de coeficientes con la aritmética modular de dual_check. */
"use strict";
const {inverse,collision} = require("./dual_check.js");
function span() {
  let all=0, afterZero=0, tested=0;
  const remaining=[];
  for(let q=2298;q<=3444;q++) {
    for(let p=3;p+q<=3447;p++) {
      const [g,step,inv]=inverse(p,q);
      const limit=Math.floor((3456-p-q)/3);
      const num=limit-2;
      all+=num*(3448-p-q)-3*num*(num-1)/2;
      if(step<=255) continue;
      for(let a=3;a<=limit;a++) {
        if(collision(a,p,q,0,0,g,step,inv))continue;
        tested++;
        const end=446979-3*a-p-q;
        afterZero+=end-443523+1;
        for(let D=443523;D<=end;D++){
          if(!collision(a,p,q,D-a,1,g,step,inv))remaining.push([a,a+p,a+q,D]);
        }
      }
    }
  }
  return {candidates:all,triples:tested,after:[afterZero,remaining.length],remaining};
}
if(require.main===module)console.log(JSON.stringify(span()));
module.exports={span};
