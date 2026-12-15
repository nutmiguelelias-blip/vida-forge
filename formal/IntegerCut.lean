import Init

/- G33C. Cuatro verdades enteras comparten una suma con error y un solo corte.
   Todos los errores de este archivo son sumas de cuadrados en cuatro muestras.
   No se eligen fotos ni se compara rendimiento estadístico en esta prueba. -/
namespace Vida.IntegerCut

structure Block where
  a : Int
  b : Int
  c : Int
  d : Int

def sum (p : Block) : Int := p.a+p.b+p.c+p.d
def contrast (p : Block) : Int := p.a+p.b-p.c-p.d
def loss (p x : Block) : Int :=
  (p.a-x.a)^2 + (p.b-x.b)^2 + (p.c-x.c)^2 + (p.d-x.d)^2
def times4 (p : Block) : Block := ⟨4*p.a,4*p.b,4*p.c,4*p.d⟩

def admissible (p : Block) : Prop :=
  0 ≤ p.a ∧ p.a ≤ 255 ∧ 0 ≤ p.b ∧ p.b ≤ 255 ∧
  0 ≤ p.c ∧ p.c ≤ 255 ∧ 0 ≤ p.d ∧ p.d ≤ 255 ∧
  3 ≤ sum p ∧ sum p ≤ 5 ∧ contrast p < 0

def A : Block := ⟨0,1,1,1⟩
def B : Block := ⟨1,0,1,1⟩
def C : Block := ⟨1,1,2,1⟩
def D : Block := ⟨1,1,1,2⟩
def center : Block := ⟨1,1,1,1⟩
-- Q es cuatro veces (3/4,3/4,5/4,5/4). Se evitan aproximaciones.
def Q : Block := ⟨3,3,5,5⟩
def totalLoss (p : Block) : Int := loss p A + loss p B + loss p C + loss p D

theorem indistinguishable :
    admissible A ∧ admissible B ∧ admissible C ∧ admissible D ∧
    contrast center = 0 ∧ sum center = 4 ∧
    loss center A = 1 ∧ loss center B = 1 ∧ loss center C = 1 ∧ loss center D = 1 := by
  unfold admissible
  decide

theorem fraction_improves (x : Block) (h : contrast x < 0) :
    loss Q (times4 x) + 4 ≤ 16 * loss center x := by
  have e : loss Q (times4 x) = 16 * loss center x + 4 + 8 * contrast x := by
    simp only [loss,Q,times4,center,contrast]
    grind
  omega

theorem precise_fraction :
    sum Q = 16 ∧ contrast Q = -4 ∧
    loss Q (times4 A) = 12 ∧ loss Q (times4 B) = 12 ∧
    loss Q (times4 C) = 12 ∧ loss Q (times4 D) = 12 := by
  decide

private def penalty (x : Int) := 4*x^2+2*x

private theorem unit_gap (z : Int) :
    0 ≤ penalty z ∧ (z ≠ 0 → 2 ≤ penalty z) := by
  by_cases h : z = 0
  · subst z
    decide
  by_cases h' : 0 < z
  · have hz : 0 ≤ z*z := Int.mul_nonneg (by omega) (by omega)
    have e : penalty z = 4*(z*z) + 2*z := by unfold penalty; grind
    omega
  · have hz : 0 ≤ (-z)*(-z-1) := Int.mul_nonneg (by omega) (by omega)
    have e : penalty z = 4*((-z)*(-z-1)) - 2*z := by unfold penalty; grind
    omega

theorem integer_sum_lower (p : Block) (h : contrast p < 0) :
    6 ≤ totalLoss p := by
  have e : totalLoss p = 4 + penalty (p.a-1) + penalty (p.b-1)
      + penalty (1-p.c) + penalty (1-p.d) := by
    simp only [totalLoss,loss,penalty,A,B,C,D]
    grind
  have ha := unit_gap (p.a-1)
  have hb := unit_gap (p.b-1)
  have hc := unit_gap (1-p.c)
  have hd := unit_gap (1-p.d)
  unfold contrast at h
  omega

theorem integer_conflict (p : Block) (h : contrast p < 0) :
    2 ≤ loss p A ∨ 2 ≤ loss p B ∨ 2 ≤ loss p C ∨ 2 ≤ loss p D := by
  have hh := integer_sum_lower p h
  unfold totalLoss at hh
  omega

theorem cannot_protect_every_truth (p : Block) (h : contrast p < 0) :
    ∃ x, admissible x ∧ loss center x < loss p x := by
  obtain ⟨ha,hb,hc,hd,_,_,ea,eb,ec,ed⟩ := indistinguishable
  rcases integer_conflict p h with a|b|c|d
  · exact ⟨A,ha,by omega⟩
  · exact ⟨B,hb,by omega⟩
  · exact ⟨C,hc,by omega⟩
  · exact ⟨D,hd,by omega⟩

-- El mínimo del máximo es 2 en este conjunto de cuatro testigos.
-- Se logra 6 en la suma. No se afirman estas cotas superiores fuera del conjunto.
theorem attained :
    totalLoss A = 6 ∧ totalLoss B = 6 ∧ totalLoss C = 6 ∧ totalLoss D = 6 ∧
    loss A A = 0 ∧ loss A B = 2 ∧ loss A C = 2 ∧ loss A D = 2 := by
  decide

end Vida.IntegerCut

#print axioms Vida.IntegerCut.indistinguishable
#print axioms Vida.IntegerCut.fraction_improves
#print axioms Vida.IntegerCut.precise_fraction
#print axioms Vida.IntegerCut.integer_sum_lower
#print axioms Vida.IntegerCut.integer_conflict
#print axioms Vida.IntegerCut.cannot_protect_every_truth
#print axioms Vida.IntegerCut.attained
