import Std

namespace Vida.Mask16

def base : List Nat :=
  [0,32,3,12,20,24,37,42,50,25,1,2,15,60,23,33,59,22,6,63,31]

-- Una cifra binaria encendida en la posición k pesa exactamente 2^k.
-- Restar ese peso sin préstamo borra solo esa cifra.
def cubierto (s : Nat) : Prop :=
  s ∈ base ∨ ∃ k : Fin 6, (s / 2^k.val) % 2 = 1 ∧ s - 2^k.val ∈ base

theorem cobertura (s : Nat) (hs : s < 64) : cubierto s := by
  have todos : ∀ t : Fin 64, t.val ∈ base ∨
      ∃ k : Fin 6, (t.val / 2^k.val) % 2 = 1 ∧ t.val - 2^k.val ∈ base := by
    decide
  exact todos ⟨s,hs⟩

theorem empaqueta (h t : Nat) (hh : h < 1024) (ht : t < 64) :
    (64*h+t)/64 = h ∧ 64*h+t < 65536 ∧ (64*h+t)%64 = t := by omega

-- La descomposición en parte alta, cifra y resto especifica el cambio exacto.
theorem prefijo (h s : Nat) (hh : h < 1024) (hs : s < 64) :
    ∃ t ∈ base, (64*h+t)/64 = h ∧ 64*h+t < 65536 ∧
      (s = t ∨ ∃ k : Fin 6, ∃ a b : Nat, b < 2^k.val ∧
        64*h+s = 2^(k.val+1)*a + 2^k.val + b ∧
        64*h+t = 2^(k.val+1)*a + b) := by
  rcases cobertura s hs with mem | ⟨k, on, mem⟩
  · exact ⟨s, mem, by omega, by omega, Or.inl rfl⟩
  have p := empaqueta h (s - 2^k.val) hh (Nat.lt_of_le_of_lt (Nat.sub_le _ _) hs)
  refine ⟨s - 2^k.val, mem, p.1, p.2.1, Or.inr ⟨k, ?_⟩⟩
  refine ⟨(64*h+s) / 2^(k.val+1), s % 2^k.val, ?_⟩
  have casos : k.val = 0 ∨ k.val = 1 ∨ k.val = 2 ∨ k.val = 3 ∨
      k.val = 4 ∨ k.val = 5 := by omega
  rcases casos with e|e|e|e|e|e <;> rw [e] at on ⊢ <;> simp at on ⊢ <;> omega

-- Los índices se enumeran primero por prefijo y después por posición.
-- Los últimos 341 índices añaden una palabra cada uno.
def palabra (i : Nat) : Nat :=
  if i < 21504 then 64*(i/21) + base[i%21]! else 64*(i-21504) + 47

def catalogo (x : Nat) : Prop :=
  x < 65536 ∧ (x%64 ∈ base ∨ (x/64 < 341 ∧ x%64 = 47))

theorem tabla : base.length = 21 ∧ base.Nodup ∧ 47 ∉ base ∧
    (∀ s ∈ base, s < 64) := by decide

def indice (x : Nat) : Nat :=
  if x%64 = 47 then 21504+x/64 else 21*(x/64)+base.idxOf (x%64)

theorem ida (i : Nat) (hi : i < 21845) :
    catalogo (palabra i) ∧ indice (palabra i) = i := by
  unfold catalogo indice palabra
  split
  · have datos : ∀ j : Fin 21, base[j.val]! ∈ base ∧
        base.idxOf (base[j.val]!) = j.val := by decide
    obtain ⟨mem, inv⟩ := datos ⟨i%21, by omega⟩
    change base[i%21]! ∈ base at mem
    change base.idxOf (base[i%21]!) = i%21 at inv
    have dif : base[i%21]! ≠ 47 := fun e => tabla.2.2.1 (e ▸ mem)
    obtain ⟨div, lt, rest⟩ := empaqueta (i/21) _ (by omega) (tabla.2.2.2 _ mem)
    rw [rest, div, ite_eq_right dif, inv]
    exact ⟨⟨lt, Or.inl mem⟩, by omega⟩
  · obtain ⟨div, lt, rest⟩ := empaqueta (i-21504) 47 (by omega) (by decide)
    rw [rest, div, ite_eq_left rfl]
    exact ⟨⟨lt, Or.inr ⟨by omega, rfl⟩⟩, by omega⟩

theorem vuelta (x : Nat) (hx : catalogo x) :
    indice x < 21845 ∧ palabra (indice x) = x := by
  obtain ⟨lt, mem | ⟨h, e⟩⟩ := hx
  · have datos : ∀ s ∈ base, base.idxOf s < 21 ∧ base[base.idxOf s]! = s := by decide
    obtain ⟨bound, inv⟩ := datos _ mem
    have dif : x%64 ≠ 47 := fun e => tabla.2.2.1 (e ▸ mem)
    unfold palabra indice
    rw [ite_eq_right dif, ite_eq_left (by omega)]
    have d : (21*(x/64)+base.idxOf (x%64))/21 = x/64 := by omega
    have m : (21*(x/64)+base.idxOf (x%64))%21 = base.idxOf (x%64) := by omega
    rw [d, m, inv]
    omega
  · unfold palabra indice
    rw [ite_eq_left e, ite_eq_right (by omega)]
    omega

-- Cada palabra tiene exactamente un índice en el intervalo indicado.
theorem cardinalidad (x : Nat) :
    catalogo x ↔ ∃ i, (i < 21845 ∧ palabra i = x) ∧
      ∀ j, (j < 21845 ∧ palabra j = x) → j = i := by
  constructor
  · intro hx
    refine ⟨indice x, vuelta x hx, ?_⟩
    rintro i ⟨hi, rfl⟩
    exact (ida i hi).2.symm
  · rintro ⟨i, ⟨hi, rfl⟩, _⟩
    exact (ida i hi).1

theorem protege (i : Nat) (hi : i < 21845) (z : Int)
    (hz : -1 ≤ z - (3*(i : Int)+1) ∧ z - (3*(i : Int)+1) ≤ 1) :
    0 ≤ z ∧ z < 65536 ∧ z/3 = (i : Int) := by omega

theorem recupera_palabra (x : Nat) (hx : catalogo x) (z : Int)
    (hz : -1 ≤ z - (3*(indice x : Int)+1) ∧ z - (3*(indice x : Int)+1) ≤ 1) :
    0 ≤ z ∧ z < 65536 ∧ palabra (z/3).toNat = x := by
  obtain ⟨hi, inv⟩ := vuelta x hx
  obtain ⟨lo, up, dec⟩ := protege _ hi z hz
  exact ⟨lo, up, by rw [dec, Int.toNat_natCast, inv]⟩

#print axioms recupera_palabra
#print axioms cobertura
#print axioms prefijo
#print axioms tabla
#print axioms empaqueta
#print axioms ida
#print axioms vuelta
#print axioms cardinalidad
#print axioms protege
end Vida.Mask16
