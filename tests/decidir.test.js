'use strict'
const {test}=require('node:test')
const assert=require('node:assert/strict')
const engine=require('../web/decidir-core.js')
const answers=require('../results/sequence/six.json')
const integer=require('../results/sequence/rounding/integer.json')

const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-10, x+' != '+y)
test('Se enumeran exactamente los 51 dibujos enteros compatibles',()=>{
  assert.equal(engine.integers.length,51)
  const saved=new Map(integer.feasible.map(a=>[a.p.join(),a]))
  for(const p of engine.integers){
    const v=engine.stats(p)
    assert.ok(v.valid&&v.harmed>0&&v.worst>=2)
    assert.deepEqual(v.errors,saved.get(p.join()).errors)
    saved.delete(p.join())
  }
  assert.equal(saved.size,0)
  assert.deepEqual(engine.stats(engine.projection).errors,[.75,.75,.75,.75])
  assert.deepEqual(engine.stats(engine.base).errors,[1,1,1,1])
})
test('Todos los caminos de los nueve juegos reproducen los riesgos exactos',()=>{
  assert.equal(engine.questions.length,answers.cases.length)
  engine.questions.forEach((q,i)=>{
    const reference=answers.cases[i]
    assert.deepEqual(q.policy,reference.policy)
    assert.deepEqual(q.best_fixed,reference.best_fixed)
    for(const plan of ['adaptive','fixed']){
      let prob=0,risk=0
      for(let code=0;code<2**q.T;code++){
        const steps=[]
        for(let j=0;j<q.T;j++){
          const r=engine.inspect(q,steps,plan)
          assert.ok(Number.isInteger(r.next))
          near(r.prob.reduce((a,b)=>a+b),1)
          near(r.marginal.reduce((a,b)=>a+b),2)
          steps.push({index:r.next,answer:(code>>j)&1})
        }
        const r=engine.inspect(q,steps,plan)
        assert.equal(r.next,null)
        risk+=r.pathProb*r.risk
        prob+=r.pathProb
      }
      near(prob,1)
      near(risk,reference.risk[plan].value)
      near(risk,engine.fraction(q[plan]))
    }
  })
})
test('Dos respuestas iguales o distintas dan preguntas diferentes',()=>{
  const q=engine.questions[3]
  const a=[{index:0,answer:0}]
  assert.equal(engine.inspect(q,[...a,{index:1,answer:0}]).next,0)
  assert.equal(engine.inspect(q,[...a,{index:1,answer:1}]).next,2)
  assert.equal(engine.inspect(q,a,'manual',3).next,3)
  const reset=engine.inspect(engine.questions[6],a)
  for(const v of reset.marginal)near(v,.5)
  assert.throws(()=>engine.inspect(q,[{index:-1,answer:0}]))
})
