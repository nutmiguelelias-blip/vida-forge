'use strict'
// Las fracciones y las políticas se verifican contra results/sequence/six.json.
const Decide = (() => {
  const questions = [
    {"T":1,"error":"1/6","cut":"0","turn_if_no_cut":"0","policy":{"pixel":0},"best_fixed":[0],"fixed":"23/108","adaptive":"23/108"},
    {"T":2,"error":"1/6","cut":"0","turn_if_no_cut":"0","policy":{"pixel":0,"after":{"0":{"pixel":1},"1":{"pixel":1}}},"best_fixed":[0,1],"fixed":"1523/8556","adaptive":"1523/8556"},
    {"T":3,"error":"1/6","cut":"0","turn_if_no_cut":"0","policy":{"pixel":0,"after":{"0":{"pixel":1,"after":{"0":{"pixel":0},"1":{"pixel":2}}},"1":{"pixel":1,"after":{"0":{"pixel":2},"1":{"pixel":0}}}}},"best_fixed":[0,1,2],"fixed":"4345/30132","adaptive":"4345/30132"},
    {"T":4,"error":"1/6","cut":"0","turn_if_no_cut":"0","policy":{"pixel":0,"after":{"0":{"pixel":1,"after":{"0":{"pixel":0,"after":{"0":{"pixel":1},"1":{"pixel":0}}},"1":{"pixel":2,"after":{"0":{"pixel":3},"1":{"pixel":3}}}}},"1":{"pixel":1,"after":{"0":{"pixel":2,"after":{"0":{"pixel":3},"1":{"pixel":3}}},"1":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":1}}}}}}},"best_fixed":[0,1,2,3],"fixed":"6685/56628","adaptive":"4650245/40375764"},
    {"T":4,"error":"1/10","cut":"0","turn_if_no_cut":"0","policy":{"pixel":0,"after":{"0":{"pixel":1,"after":{"0":{"pixel":0,"after":{"0":{"pixel":1},"1":{"pixel":0}}},"1":{"pixel":2,"after":{"0":{"pixel":3},"1":{"pixel":3}}}}},"1":{"pixel":1,"after":{"0":{"pixel":2,"after":{"0":{"pixel":3},"1":{"pixel":3}}},"1":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":1}}}}}}},"best_fixed":[0,1,2,3],"fixed":"39723/564652","adaptive":"202695891/3031616588"},
    {"T":3,"error":"1/6","cut":"1/10","turn_if_no_cut":"0","policy":{"pixel":0,"after":{"0":{"pixel":1,"after":{"0":{"pixel":0},"1":{"pixel":2}}},"1":{"pixel":1,"after":{"0":{"pixel":2},"1":{"pixel":0}}}}},"best_fixed":[0,1,2],"fixed":"35008453/215332992","adaptive":"12409324007/76770892800"},
    {"T":3,"error":"1/6","cut":"1","turn_if_no_cut":"0","policy":{"pixel":0,"after":{"0":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":0}}},"1":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":0}}}}},"best_fixed":[0,0,0],"fixed":"23/108","adaptive":"23/108"},
    {"T":4,"error":"1/6","cut":"0","turn_if_no_cut":"1","policy":{"pixel":0,"after":{"0":{"pixel":0,"after":{"0":{"pixel":0,"after":{"0":{"pixel":1},"1":{"pixel":0}}},"1":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":0}}}}},"1":{"pixel":0,"after":{"0":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":0}}},"1":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":1}}}}}}},"best_fixed":[0,0,0,0],"fixed":"6685/56628","adaptive":"4650245/40375764"},
    {"T":4,"error":"1/6","cut":"1/10","turn_if_no_cut":"1/2","policy":{"pixel":0,"after":{"0":{"pixel":0,"after":{"0":{"pixel":0,"after":{"0":{"pixel":0},"1":{"pixel":1}}},"1":{"pixel":1,"after":{"0":{"pixel":1},"1":{"pixel":0}}}}},"1":{"pixel":0,"after":{"0":{"pixel":1,"after":{"0":{"pixel":0},"1":{"pixel":1}}},"1":{"pixel":0,"after":{"0":{"pixel":1},"1":{"pixel":0}}}}}}},"best_fixed":[0,0,0,0],"fixed":"49506073300644276806923/246812574409177843595760","adaptive":"2746171045592021921866742712437/13858798341716215902031386111600"}
  ]
  const four = [[0,1,1,1],[1,0,1,1],[1,1,2,1],[1,1,1,2]]
  const base = [1,1,1,1]
  const projection = [.75,.75,1.25,1.25]
  const add = v => v.reduce((a,b) => a+b,0)
  const unit = a => a.map(value => value/add(a))
  const equals = (v,w) => v.every((x,i) => x===w[i])
  function loss(x,y) {
    return add(x.map((z,k) => (z-y[k])**2))
  }
  function stats(x) {
    const upper = x[0]+x[1]
    const lower = x[2]+x[3]
    const total = upper+lower
    const valid = Math.abs(total-4)<=1 && upper<lower
    const errors = four.map(y => loss(x,y))
    const harmed = errors.filter(z => z>1).length
    return {upper,lower,total,valid,errors,harmed,worst:Math.max(...errors)}
  }

  // Por el límite en la suma ninguna casilla supera cinco.
  const integers = []
  for (let a=0;a<=5;a++) for (let b=0;b<=5;b++) {
    for (let c=0;c<=5;c++) for (let d=0;d<=5;d++) {
      const trial = [a,b,c,d]
      if (stats(trial).valid) integers.push(trial)
    }
  }
  integers.sort((x,y) => add(stats(x).errors)-add(stats(y).errors))
  const draws = [[0,0,1,1],[0,1,0,1],[0,1,1,0],[1,0,0,1],[1,0,1,0],[1,1,0,0]]
  const rotated = draws.map(([a,b,c,d]) => draws.findIndex(z => equals(z,[c,a,d,b])))
  function fraction(t) {
    const [a,b=1] = t.split('/').map(Number)
    return a/b
  }

  // La respuesta cambia las probabilidades de los seis dibujos.
  function advance(prob,index,answer,trial,left) {
    const p = fraction(trial.error)
    let weights = prob.map((v,k) => v*(draws[k][index]===answer?1-p:p))
    const branch = add(weights)
    weights=unit(weights)
    if (left) {
      const reset = fraction(trial.cut), turn = fraction(trial.turn_if_no_cut)
      const next = new Array(6).fill(reset/6)
      weights.forEach((w,k) => {
        next[k]+=w*(1-reset)*(1-turn)
        next[rotated[k]]+=w*(1-reset)*turn
      })
      weights=unit(next)
    }
    return {weights,branch}
  }

  function inspect(trial,steps,plan='adaptive',chosen=0) {
    if (!['manual','fixed','adaptive'].includes(plan) || steps.length>trial.T)
      throw RangeError('Plan o pasos no válidos')
    let node=trial.policy, prob=new Array(6).fill(1/6)
    let pathProb=1
    steps.forEach(({index,answer},i) => {
      if (![0,1,2,3].includes(index) || ![0,1].includes(answer))
        throw RangeError('Casilla o lectura inválida')
      const part=advance(prob,index,answer,trial,i+1<trial.T)
      prob=part.weights
      pathProb*=part.branch
      node=node?.after?.[answer]
    })
    const n=steps.length
    const next=n===trial.T?null:plan==='manual'?chosen:plan==='fixed'?trial.best_fixed[n]:node.pixel
    const marginal=[0,1,2,3].map(i => add(prob.map((w,j)=>w*draws[j][i])))
    const risk=add(marginal.map(p => p*(1-p)))/4
    return {prob,next,marginal,risk,pathProb}
  }
  return {questions,base,projection,four,integers,draws,equals,stats,inspect,fraction,loss}
})()
if (typeof module!=='undefined') module.exports=Decide
