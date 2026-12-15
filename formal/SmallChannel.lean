import Std

namespace Vida.SmallChannel

/-- Cada centro deja sitio para un error de una unidad en ambos sentidos. -/
def centro (j : Nat) : Int := 3 * (j : Int) + 1

-- La resta ocurre en los enteros, de modo que también cubrimos el error −1.
theorem recuperar (j : Nat) (hj : j < 169) (z : Int)
    (h : -1 ≤ z - centro j ∧ z - centro j ≤ 1) :
    0 ≤ z ∧ z ≤ 506 ∧ z / 3 = (j : Int) := by
  unfold centro at h
  omega

-- Solo exigimos las condiciones en el prefijo ocupado por los n símbolos.
theorem capacidad (n : Nat) (c : Nat → Int)
    (margen : ∀ i, i < n → 0 ≤ c i - 1 ∧ c i + 1 ≤ 511)
    (separacion : ∀ i, i + 1 < n → c i + 3 ≤ c (i + 1)) :
    n ≤ 170 := by
  have piso : ∀ i : Nat, i < n → centro i ≤ c i := by
    intro i
    induction i with
    | zero =>
      intro hi
      have := margen 0 hi
      unfold centro
      omega
    | succ i ih =>
      intro hi
      have prev := ih (by omega)
      have sep := separacion i hi
      unfold centro at *
      omega
  by_cases hn : n ≤ 170
  · exact hn
  have lo := piso 170 (by omega)
  have hi := margen 170 (by omega)
  unfold centro at lo
  omega

-- El límite se alcanza. El símbolo adicional usa el centro 508.
theorem caben_170 :
    (∀ i, i < 170 → 0 ≤ centro i - 1 ∧ centro i + 1 ≤ 511) ∧
    (∀ i, i + 1 < 170 → centro i + 3 ≤ centro (i + 1)) := by
  unfold centro
  constructor <;> intros <;> omega

/-- Incremento de pérdida respecto del control, en unidades enteras con signo. -/
abbrev Danio := Int → Int

def permitido (e : Int) : Prop := -1 ≤ e ∧ e ≤ 1

def peor (f : Danio) := max (f (-1)) (max (f 0) (f 1))

theorem cota (f : Danio) (e : Int) (h : permitido e) : f e ≤ peor f := by
  unfold permitido at h
  have casos : e = -1 ∨ e = 0 ∨ e = 1 := by omega
  unfold peor
  rcases casos with he | he | he <;> subst e <;> omega

theorem alcanza (f : Danio) : ∃ e, permitido e ∧ f e = peor f := by
  unfold permitido peor
  by_cases h : f (-1) ≥ max (f 0) (f 1)
  · exact ⟨-1, by omega⟩
  by_cases k : f 0 ≥ f 1
  · exact ⟨0, by omega⟩
  · exact ⟨1, by omega⟩

def techo (r g b : Danio) := peor r + peor g + peor b

-- El daño es aditivo y cada canal depende solo de su propio error.
theorem cota_rgb (r g b : Danio) (x y z : Int)
    (hx : permitido x) (hy : permitido y) (hz : permitido z) :
    r x + g y + b z ≤ techo r g b := by
  have := cota r x hx
  have cg := cota g y hy
  have cb := cota b z hz
  unfold techo
  omega

-- Como son posibles los 27 triples, podemos juntar los tres testigos.
theorem alcanza_rgb (r g b : Danio) :
    ∃ x y z, permitido x ∧ permitido y ∧ permitido z ∧
      r x + g y + b z = techo r g b := by
  obtain ⟨x, hx, hr⟩ := alcanza r
  obtain ⟨y, hy, hg⟩ := alcanza g
  obtain ⟨z, hz, hb⟩ := alcanza b
  exact ⟨x, y, z, hx, hy, hz, by rw [hr, hg, hb, techo]⟩

-- El emisor decide antes de conocer los errores. El control aporta cero.
def filtrado (r g b : Danio) (x y z : Int) : Int :=
  if techo r g b ≤ 0 then r x + g y + b z else 0

theorem garantia (r g b : Danio) (x y z : Int)
    (hx : permitido x) (hy : permitido y) (hz : permitido z) :
    filtrado r g b x y z ≤ 0 := by
  have h := cota_rgb r g b x y z hx hy hz
  unfold filtrado
  split <;> omega

#print axioms recuperar
#print axioms capacidad
#print axioms caben_170
#print axioms cota_rgb
#print axioms alcanza_rgb
#print axioms garantia

end Vida.SmallChannel
