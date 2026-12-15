import Anchura

namespace Vida

def canal (m p : Int) (x : Bloque) := p*x.2.1+(m+1)*x.2.2.1+peso m p*x.2.2.2

-- La última muestra es el cociente o una unidad menos.
def alto (m p s z : Int) := (z-p*s+p*m)/(peso m p-p)

theorem dos_candidatos {m p : Int} (hp : 0 < p) (hm : p ≤ m) (x : Bloque) (h : ok m x) :
    let u := alto m p (total x) (canal m p x)
    u = x.2.2.2 ∨ u-1 = x.2.2.2 := by
  obtain ⟨a,b,c,d⟩ := x
  simp only [total,canal,alto,ok,Caja,MeasuredBlock.valid] at *
  have sq : 0 ≤ (m+1-2*p)*(m+1-2*p) := by
    by_cases v : 0 ≤ m+1-2*p
    · exact Int.mul_nonneg v v
    exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)
  have nz := Int.mul_nonneg (show 0 ≤ m+1 by omega) (show 0 ≤ m by omega)
  have id : 4*(peso m p-p)=3*(m+1)*(m+1)+(m+1-2*p)*(m+1-2*p) := by
    unfold peso; grind
  have tt : (m+1)*(m+1)=(m+1)*m+(m+1) := by grind
  rw [Int.mul_assoc] at id
  have pos : 0 < peso m p-p := by omega
  have gap : (m+1)*m < 2*(peso m p-p) := by omega
  let r := p*b+(m+1)*c+peso m p*d-p*(a+b+c+d)+p*m
  have rel : r=d*(peso m p-p)+p*(m-a)+(m+1-p)*c := by unfold r; grind
  have u := Int.mul_nonneg (show 0 ≤ p by omega) (show 0 ≤ m-a by omega)
  have v := Int.mul_nonneg (show 0 ≤ m+1-p by omega) (show 0 ≤ c by omega)
  have u' := Int.mul_le_mul_of_nonneg_left (show m-a ≤ m by omega) (show 0 ≤ p by omega)
  have v' := Int.mul_le_mul_of_nonneg_left (show c ≤ m by omega) (show 0 ≤ m+1-p by omega)
  have mm : p*m+(m+1-p)*m=(m+1)*m := by grind
  have l : d ≤ r/(peso m p-p) := (Int.le_ediv_iff_mul_le pos).mpr (by omega)
  have i : r/(peso m p-p) < d+2 := by
    apply (Int.ediv_lt_iff_lt_mul pos).mpr
    rw [Int.add_mul]
    omega
  change r/(peso m p-p)=d ∨ r/(peso m p-p)-1=d
  omega

def candidato (m p inv s z d : Int) : Bloque :=
  let b := (inv*(z-peso m p*d)) % (m+1)
  let c := (z-peso m p*d-p*b)/(m+1)
  (s-b-c-d,b,c,d)

theorem acierto {m p inv v : Int} (cop : inv*p+v*(m+1)=1)
    (x : Bloque) (h : ok m x) :
    candidato m p inv (total x) (canal m p x) x.2.2.2 = x := by
  obtain ⟨a,b,c,d⟩ := x
  simp only [ok,Caja,MeasuredBlock.valid] at h
  have eq : inv*(p*b+(m+1)*c+peso m p*d-peso m p*d)=b+(m+1)*(inv*c-v*b) := by
    have := congrArg (fun k => k*b) cop
    grind
  simp only [candidato,canal,total,Prod.mk.injEq]
  rw [eq,Int.add_mul_emod_self_left,Int.emod_eq_of_lt (by omega) (by omega),
    show p*b+(m+1)*c+peso m p*d-peso m p*d-p*b=(m+1)*c by grind,
    Int.mul_ediv_cancel_left _ (by omega : m+1 ≠ 0)]
  simp
  omega

def pasa (m p s z : Int) (x : Bloque) := ok m x ∧ total x=s ∧ canal m p x=z

instance (m p s z : Int) (x : Bloque) : Decidable (pasa m p s z x) := by
  unfold pasa ok Caja MeasuredBlock.valid
  infer_instance

def inversor (m p inv s z : Int) : Option Bloque :=
  let d := alto m p s z
  let x := candidato m p inv s z d
  let y := candidato m p inv s z (d-1)
  if pasa m p s z x then some x else if pasa m p s z y then some y else none

theorem valido_inversor {m p inv s z : Int} {x : Bloque}
    (h : inversor m p inv s z=some x) : pasa m p s z x := by
  unfold inversor at h
  dsimp only at h
  split at h
  · cases h; assumption
  split at h
  · cases h; assumption
  contradiction

theorem inversor_correcto {m p inv v : Int} (hp : 0 < p) (hm : p ≤ m)
    (cop : inv*p+v*(m+1)=1) (x : Bloque) (h : ok m x) :
    inversor m p inv (total x) (canal m p x) = some x := by
  have unico' (y : Bloque) (g : pasa m p (total x) (canal m p x) y) : y=x := by
    have r := (distancia m 0 0 p (m+1) (peso m p) (by decide)).mpr (mascara_general hp hm cop)
    obtain ⟨a,b,c,d⟩ := y
    obtain ⟨u,w,t,l⟩ := x
    simp only [Prod.mk.injEq]
    exact r a b c d u w t l 0 0 g.1 h g.2.1 (by decide) (by decide) (by decide) (by decide)
      (by simpa only [canal,Int.zero_mul,Int.zero_add,Int.add_zero] using g.2.2)
  have si : pasa m p (total x) (canal m p x) x := ⟨h,rfl,rfl⟩
  have ac := acierto cop x h
  have dos := dos_candidatos hp hm x h
  dsimp only at dos
  unfold inversor
  dsimp only
  split
  next ok' => exact congrArg some (unico' _ ok')
  next no =>
    rcases dos with a|a
    · rw [a,ac] at no
      exact False.elim (no si)
    rw [a,ac,ite_eq_left si]

-- Procedimiento completo para dos lecturas enteras con error de una unidad.
def recuperar (s y : Int) : Option Bloque :=
  let u := (y+1)/3
  let z := (u-s+1)/3
  inversor 255 127 127 (u-3*z) z

theorem recuperar_todo (x : Bloque) (h : ok 255 x) (l i : Int)
    (hl : -1 ≤ l ∧ l ≤ 1) (hi : -1 ≤ i ∧ i ≤ 1) :
    recuperar (total x+l) (segunda 3 1146 2307 443523 x+i) = some x := by
  have a := desdoblar 1 1 (total x) (canal 255 127 x) l i (by decide) (by decide) hl hi
  let y := segunda 3 1146 2307 443523 x+i
  let u := (y+1)/3
  let z := (u-(total x+l)+1)/3
  have eq : segunda 3 1146 2307 443523 x=3*(3*canal 255 127 x+total x) := by
    simp only [segunda,canal,total,show peso 255 127=49280 by decide]
    omega
  change inversor 255 127 127 (u-3*z) z = some x
  have correct : z=canal 255 127 x ∧ u-3*z=total x := by
    unfold z u y
    rw [eq]
    exact a
  rw [correct.2,correct.1]
  exact inversor_correcto (v:=-63) (by decide) (by decide) (by decide) x h

end Vida
