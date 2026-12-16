/* Buscar empates sin recorrer todos los bloques. JS usa enteros exactos hasta 2^53. */
(function(root,factory){
  if(typeof module==="object"&&module.exports)module.exports=factory();
  else root.CheckWeights=factory();
})(globalThis,function(){
  "use strict";
  const valid=w=>Number.isSafeInteger(w)&&w>=0&&w<=4294967295;
  const sum=xs=>xs.reduce((s,v)=>s+v,0);
  const dot=(w,x)=>x.reduce((s,v,j)=>s+w[j]*v,0);
  // División euclídea. Evita truncar a 32 bits y corrige restos negativos.
  function quotient(x,y){
    const r=x%y;
    return (x-r)/y - (r<0 ? 1:0);
  }
  function check(weights,maximum=255){
    if(!Array.isArray(weights)||weights.length!==4||!Array.from(weights).every(valid)||
       !Number.isInteger(maximum)||maximum<1||maximum>255)throw RangeError("weights");
    const order=[0,1,2,3].sort((i,j)=>weights[i]-weights[j]);
    const sorted=order.map(i=>weights[i]);
    const [A,B,C,D]=sorted;
    let trials=0;
    function collision(delta){
      const u=[0,0,0,0];
      for(let j=0;j<4;j++)u[order[j]]=delta[j];
      const x=u.map(k=>Math.max(k,0)),y=u.map(k=>Math.max(-k,0));
      const a=[sum(x),dot(weights,x)],b=[sum(y),dot(weights,y)];
      const common=a.map((r,i)=>Math.floor((r+b[i])/2));
      const e=a.map((r,i)=>common[i]-r),g=b.map((r,i)=>common[i]-r);
      if(Math.max(...x,...y)>maximum||!u.some(k=>k!==0)||[...e,...g].some(k=>Math.abs(k)>1))
        throw Error("witness");
      return {safe:false,first:x,second:y,clean:[a,b],common,errors:[e,g],trials};
    }
    if(A<3)return collision([1,0,0,0]);
    for(let j=1;j<4;j++)if(sorted[j]-sorted[j-1]<3){
      const delta=[0,0,0,0];delta[j]=1;delta[j-1]=-1;
      return collision(delta);
    }
    const p=B-A,q=C-A,w=D-A;
    // Si existe un par, al intercambiarlo podemos suponer d >= 0.
    for(let d=0;d<=maximum;d++)for(let t=-2;t<=2;t++)for(let u=-maximum;u<=maximum;u++){
      trials++;
      const target=w*d+A*t-p*u;
      // q >= 6. El intervalo de cinco enteros admite como máximo un múltiplo.
      const v=quotient(target+2,q);
      if(Math.abs(v)>maximum||q*v<target-2)continue;
      const a=t+u+v-d;
      if(Math.abs(a)>maximum||!(a||u||v||d))continue;
      return collision([a,-u,-v,d]);
    }
    return {safe:true,trials};
  }
  return check;
});
