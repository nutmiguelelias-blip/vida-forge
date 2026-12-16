import SafeBand

/- Comparación de dos reglas. Ambas reciben una sola lectura y se prueban con
   dos semillas. El mismo x debe servir para ambas semillas y para ambos rivales.
   Las componentes se presentan en el orden de los coeficientes lineales.
   El ordenamiento y el control de desbordamientos se ensayan fuera de Lean. -/

namespace Vida.SafeRound.Pair

open Vida.SafeRound

def dot (c x : V) := total fun i => c i * x i
def up (c : V) : Prop := c 0 ≤ c 1 ∧ c 1 ≤ c 2 ∧ c 2 ≤ c 3
def tip (m s : Int) : V := fun i => min m (max 0 (s - (i.val:Int)*m))

def energy (p r x : V) := loss p x + loss r x
def gain (n d : Int) (p r q t x : V) :=
  (d-n) * energy p r x - d * energy q t x

def weights (n d : Int) (p r q t : V) : V :=
  fun i => 2*(d*(q i+t i) - (d-n)*(p i+r i))

variable {m s n d l u : Int} {p r q t x a b : V}

private theorem fourTerms (n d p r q t y : Int) :
    (d-n)*((p-y)^2 + (r-y)^2) - d*((q-y)^2+(t-y)^2) =
    (d-n)*(p^2+r^2) - d*(q^2+t^2) + 2*(d*(q+t)-(d-n)*(p+r))*y - 2*n*y^2 := by
  grind

theorem form (n d : Int) (p r q t x : V) :
    gain n d p r q t x =
    (d-n)*(norm p+norm r) - d*(norm q+norm t) +
    dot (weights n d p r q t) x - 2*n*norm x := by
  have e (j : I) := fourTerms n d (p j) (r j) (q j) (t j) (x j)
  have a0 := e 0
  have a1 := e 1
  have a2 := e 2
  have a3 := e 3
  simp only [gain,energy,loss,weights,dot,norm,total]
  grind

private theorem tipParts (m s : Int) :
    tip m s 0 = min m (max 0 s) ∧
    tip m s 1 = min m (max 0 (s-m)) ∧
    tip m s 2 = min m (max 0 (s-2*m)) ∧
    tip m s 3 = min m (max 0 (s-3*m)) := by
  change min m (max 0 (s-0*m)) = _ ∧ min m (max 0 (s-1*m)) = _ ∧
      min m (max 0 (s-2*m)) = _ ∧ min m (max 0 (s-3*m)) = _
  simp

theorem tipTotal (hm : 0 ≤ m) (hs : 0 ≤ s) (hu : s ≤ 4*m) :
    box m (tip m s) ∧ total (tip m s) = s := by
  constructor
  · intro i
    unfold tip
    omega
  · have e := tipParts m s
    unfold total
    omega

-- Los tres prefijos del vértice son tan grandes como permite la caja.
private theorem prefixes (b : box m x) (sum : total x = s) :
    x 0 ≤ tip m s 0 ∧ x 0 + x 1 ≤ tip m s 0 + tip m s 1 ∧
    x 0 + x 1 + x 2 ≤ tip m s 0 + tip m s 1 + tip m s 2 := by
  have e := tipParts m s
  have a0 := b 0
  have a1 := b 1
  have a2 := b 2
  have a3 := b 3
  unfold total at sum
  omega

theorem linearMinimum (c : V) (hc : up c) (b : box m x) (sum : total x = s) :
    dot c (tip m s) ≤ dot c x := by
  have a0 := b 0
  have a1 := b 1
  have a2 := b 2
  have a3 := b 3
  have hsum := sum
  unfold total at hsum
  have ht := (tipTotal (m:=m) (s:=s) (by omega) (by omega) (by omega)).2
  have a := prefixes b sum
  let v := tip m s
  have init : c 0 ≤ c 1 ∧ c 1 ≤ c 2 ∧ c 2 ≤ c 3 := hc
  have i := Int.mul_nonneg (show 0 ≤ c 1-c 0 by omega)
    (show 0 ≤ v 0-x 0 by unfold v; omega)
  have j := Int.mul_nonneg (show 0 ≤ c 2-c 1 by omega)
    (show 0 ≤ v 0+v 1-(x 0+x 1) by unfold v; omega)
  have k := Int.mul_nonneg (show 0 ≤ c 3-c 2 by omega)
    (show 0 ≤ v 0+v 1+v 2-(x 0+x 1+x 2) by unfold v; omega)
  have eq : dot c x - dot c v =
     (c 1-c 0)*(v 0-x 0) +
     (c 2-c 1)*(v 0+v 1-(x 0+x 1)) +
     (c 3-c 2)*(v 0+v 1+v 2-(x 0+x 1+x 2)) +
     c 3*(total x-total v) := by
    simp only [dot,total]
    grind
  have last : total x-total v = 0 := by unfold v;omega
  rw [last,Int.mul_zero] at eq
  change dot c v ≤ dot c x
  omega

-- Desplazar dos enteros hacia una casilla hasta saturarla solo aumenta
-- la suma de sus cuadrados. Las dos salidas siguen perteneciendo a la caja.
private theorem squeeze (m a b : Int) (va : 0 ≤ a ∧ a ≤ m) (vb : 0 ≤ b ∧ b ≤ m) :
    let f := min m (a+b)
    let r := a+b-f
    (0 ≤ f ∧ f ≤ m) ∧ (0 ≤ r ∧ r ≤ m) ∧ a^2 + b^2 ≤ f^2 + r^2 := by
  let c := min m (a+b)
  let t := a+b-c
  have inc : a^2+b^2 ≤ c^2+t^2 := by
    have nz := Int.mul_nonneg (show 0 ≤ a-t by unfold t c; omega)
      (show 0 ≤ b-t by unfold t c; omega)
    have eq : c^2+t^2-(a^2+b^2)=2*((a-t)*(b-t)) := by
      unfold t
      grind
    omega
  exact ⟨by omega,by omega,inc⟩

theorem peakEnergy (v : box m x) (hx : total x = s) :
    norm x ≤ norm (tip m s) := by
  let a := min m (x 0+x 1)
  let b := x 0+x 1-a
  let c := min m (a+x 2)
  let d := a+x 2-c
  let u := min m (c+x 3)
  let e := c+x 3-u
  let g := min m (b+d)
  let h := b+d-g
  let w := min m (g+e)
  let i := g+e-w
  let f := min m (h+i)
  let j := h+i-f
  have k1 := squeeze m (x 0) (x 1) (v 0) (v 1)
  have k2 := squeeze m a (x 2) k1.1 (v 2)
  have k3 := squeeze m c (x 3) k2.1 (v 3)
  have k4 := squeeze m b d k1.2.1 k2.2.1
  have k5 := squeeze m g e k4.1 k3.2.1
  have k6 := squeeze m h i k4.2.1 k5.2.1
  have sum0 : x 0+x 1+x 2+x 3=s := hx
  have cap0 := v 0
  have cap1 := v 1
  have cap2 := v 2
  have cap3 := v 3
  have head : u=min m s := by
    unfold u c a
    omega
  have mass : b+d+e=s-u := by
    unfold e d b
    omega
  have next : w=min m (s-u) := by
    have lowE : 0 ≤ e := k3.2.1.1
    unfold w g
    omega
  have tail : h+i=s-u-w := by
    unfold h i
    omega
  have r : f = min m (s-u-w) := by
    unfold f
    rw [tail]
  have z : j = s-u-w-f := by unfold j;rw [tail]
  have tu := tipParts m s
  have e0 : tip m s 0 = u := by omega
  have e1 : tip m s 1 = w := by omega
  have e2 : tip m s 2 = f := by omega
  have e3 : tip m s 3 = j := by omega
  have step1 : (x 0)^2 + (x 1)^2 ≤ a^2 + b^2 := k1.2.2
  have step2 : a^2 + (x 2)^2 ≤ c^2 + d^2 := k2.2.2
  have step3 : c^2 + (x 3)^2 ≤ u^2 + e^2 := k3.2.2
  have step4 : b^2 + d^2 ≤ g^2 + h^2 := k4.2.2
  have step5 : g^2 + e^2 ≤ w^2 + i^2 := k5.2.2
  have step6 : h^2 + i^2 ≤ f^2 + j^2 := k6.2.2
  simp only [norm,total,e0,e1,e2,e3]
  omega

-- Solo se necesita que n sea no negativo. El término multiplicado por n
-- favorece el vértice con la mayor energía cuadrática.
theorem vertex (ord : up (weights n d p r q t)) (hn : 0 ≤ n) (bx : box m x)
    (hs : total x = s) :
    gain n d p r q t (tip m s) ≤ gain n d p r q t x := by
  have linear := linearMinimum _ ord bx hs
  have quadratic := Int.mul_le_mul_of_nonneg_left (peakEnergy bx hs)
    (show 0 ≤ 2*n by omega)
  rw [form,form n d p r q t x]
  omega

-- Un mínimo finito exacto. Cuando y tiene error de hasta una unidad,
-- el intervalo [l,u] contiene como máximo tres sumas enteras distintas.
theorem reduceToSums (ord : up (weights n d p r q t)) (hn : 0 ≤ n)
    (hl : 0 ≤ l) (hu : u ≤ 4*m) (hm : 0 ≤ m) (threshold : Int) :
    (∀ v, band m l u v → threshold ≤ gain n d p r q t v) ↔
      ∀ s, l ≤ s → s ≤ u → threshold ≤ gain n d p r q t (tip m s) := by
  constructor
  · intro h j hj gj
    obtain ⟨b,tot⟩ := tipTotal (s:=j) hm (by omega) (by omega)
    exact h _ ⟨b,by omega,by omega⟩
  · intro h z hz
    exact Int.le_trans (h _ hz.2.1 hz.2.2) (vertex ord hn hz.1 rfl)

theorem ratioMargin (n d : Int) (p r q t x : V) :
    gain n d p r q t x =
      d*(energy p r x - energy q t x)-n*energy p r x := by
  unfold gain
  grind

theorem exactCriterion (ord : up (weights n d p r q t)) (hn : 0 ≤ n)
    (hl : 0 ≤ l) (hu : u ≤ 4*m) (hm : 0 ≤ m) :
    (∀ x, band m l u x →
      n*energy p r x ≤ d*(energy p r x - energy q t x)) ↔
      ∀ s, l ≤ s → s ≤ u → 0 ≤ gain n d p r q t (tip m s) := by
  rw [← reduceToSums ord hn hl hu hm]
  simp only [ratioMargin]
  constructor
  · intro h z hz
    have a := h z hz
    omega
  · intro h z hz
    have a := h z hz
    omega

-- Cada grupo de cuatro tiene su propia cota y su propia verdad. El par
-- de semillas de un mismo grupo se mantiene unido hasta el final.
structure Row where
  before1 : V
  before2 : V
  after1 : V
  after2 : V
  lower : Int
  upper : Int
  chosen : Int
  other : V

def Row.value (a : Row) (n d : Int) (z : V) :=
  gain n d a.before1 a.before2 a.after1 a.after2 z

def Row.ordered (a : Row) (n d : Int) :=
  up (weights n d a.before1 a.before2 a.after1 a.after2)

structure Correct (m n d : Int) (a : Row) : Prop where
  order : a.ordered n d
  limits : 0 ≤ a.lower ∧ a.upper ≤ 4*m
  chosen_ok : a.lower ≤ a.chosen ∧ a.chosen ≤ a.upper
  other_ok : band m a.lower a.upper a.other
  least : ∀ j, a.lower ≤ j → j ≤ a.upper →
    a.value n d (tip m a.chosen) ≤ a.value n d (tip m j)

theorem localMinimum (hm : 0 ≤ m) (hn : 0 ≤ n) {a : Row} (hc : Correct m n d a) :
    band m a.lower a.upper (tip m a.chosen) ∧
    a.value n d (tip m a.chosen) ≤ a.value n d a.other := by
  have limits := hc.limits
  have sel := hc.chosen_ok
  have pt := tipTotal (s:=a.chosen) hm (by omega) (by omega)
  refine ⟨⟨pt.1,by omega,by omega⟩,?_⟩
  have test := (reduceToSums hc.order hn limits.1 limits.2 hm
    (a.value n d (tip m a.chosen))).mpr hc.least
  exact test a.other hc.other_ok

def totalScore (n d : Int) (readout : Row → V) (data : List Row) : Int :=
  (data.map fun sample => sample.value n d (readout sample)).sum

theorem jointMinimum (hm : 0 ≤ m) (hn : 0 ≤ n) (data : List Row)
    (h : ∀ a ∈ data, Correct m n d a) :
    totalScore n d (fun a => tip m a.chosen) data ≤ totalScore n d Row.other data := by
  induction data with
  | nil => exact Int.le_refl _
  | cons a rest ih =>
    have one := (localMinimum hm hn (h a (by simp))).2
    have tail := ih (fun b hb => h b (by simp [hb]))
    simp only [totalScore,List.map_cons,List.sum_cons] at tail ⊢
    omega

-- Una razón alcanzada con saldo cero y mínimo global produce el mejor
-- certificado uniforme para las mediciones de ese lote.
theorem sharp (hm : 0 ≤ m) (hn : 0 ≤ n) (data : List Row)
    (h : ∀ a ∈ data, Correct m n d a)
    (tie : totalScore n d (fun a => tip m a.chosen) data = 0) :
    0 ≤ totalScore n d Row.other data := by
  have k := jointMinimum hm hn data h
  rwa [tie] at k

-- Ejemplo de lectura 7. La etiqueta de una comparación exacta es un dato más.
def old7 : V := fun i => if i=0 ∨ i=1 then 2 else 1
def new7 : V := fun _ => 2
def empty7 : V := fun _ => 0
def cornerA : V := fun i => if i=0 then 3 else 1
def cornerB : V := fun i => if i=0 then 1 else if i=1 then 3 else 2

theorem difference7 (x : V) :
    loss new7 x - loss old7 x = 6 - 2*(x 2 + x 3) := by
  simp [loss,total,new7,old7]
  grind

theorem safe7 (h : band 255 6 8 x) :
    change empty7 old7 x ≤ -2 ∧ change empty7 new7 x ≤ -8 := by
  have hb0 := (h.1 0).1
  have hb1 := (h.1 1).1
  have low := h.2.1
  have a : change empty7 old7 x = 10 - 2 * total x - 2*(x 0 + x 1) := by
    simp [change,loss,empty7,old7,total]
    grind
  have b : change empty7 new7 x = 16 - 4 * total x := by
    simp [change,loss,empty7,new7,total]
    grind
  omega

def pick7 (answer : Bool) : V := if answer then new7 else old7

theorem impossible7 (answer : Bool) :
    ∃ x, band 255 6 8 x ∧ loss (pick7 (!answer)) x < loss (pick7 answer) x := by
  cases answer
  · refine ⟨cornerB,?_,?_⟩
    · unfold band box total cornerB
      decide
    · decide
  · refine ⟨cornerA,?_,?_⟩
    · unfold band box total cornerA
      decide
    · decide

-- La elección es óptima entre ambos, incluso fuera de la banda. Es una
-- comparación de la verdad, no una función de la suma total observada.
theorem extraBit7 (x : V) :
    loss (pick7 (decide (4 ≤ x 2+x 3))) x = min (loss old7 x) (loss new7 x) := by
  have d := difference7 x
  by_cases h : 4 ≤ x 2+x 3
  · simp only [h, decide_true, pick7, ite_true]
    omega
  · simp only [decide_eq_false h, pick7, Bool.false_eq_true, ite_false]
    omega

end Vida.SafeRound.Pair

#print axioms Vida.SafeRound.Pair.form
#print axioms Vida.SafeRound.Pair.tipTotal
#print axioms Vida.SafeRound.Pair.linearMinimum
#print axioms Vida.SafeRound.Pair.peakEnergy
#print axioms Vida.SafeRound.Pair.vertex
#print axioms Vida.SafeRound.Pair.reduceToSums
#print axioms Vida.SafeRound.Pair.ratioMargin
#print axioms Vida.SafeRound.Pair.exactCriterion
#print axioms Vida.SafeRound.Pair.localMinimum
#print axioms Vida.SafeRound.Pair.jointMinimum
#print axioms Vida.SafeRound.Pair.sharp
#print axioms Vida.SafeRound.Pair.difference7
#print axioms Vida.SafeRound.Pair.safe7
#print axioms Vida.SafeRound.Pair.impossible7
#print axioms Vida.SafeRound.Pair.extraBit7
