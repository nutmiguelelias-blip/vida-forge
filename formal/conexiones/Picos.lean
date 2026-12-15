import Costes

namespace Vida

def valorS (m s : Nat) := (inclusion m 4 s).toNat / 6
def valorQ (m q : Nat) := suma (fun i => valorS m (4*q+i)) 4

theorem valorCorrecto (m s : Nat) : valorS m s = formas m 4 s := by
  unfold valorS
  rw [← formulaS m 4 (by decide)]
  omega

theorem valorCorrectoQ (m q : Nat) : valorQ m q = nQ m q := by
  simp [valorQ,nQ,valorCorrecto,Int.natCast_add,Int.natCast_mul]

theorem catalogoS (s : Nat) : Cuenta (VectorValido 255 4 s) (valorS 255 s) := by
  rw [valorCorrecto]; exact cuentaS _ _ _

theorem catalogoQ (q : Nat) : Cuenta (Q 255 q) (valorQ 255 q) := by
  rw [valorCorrectoQ]; exact cuentaQ _ _

def unicoMax (g : Nat → Nat) (c top i : Nat) :=
  if i = c then g i == top else decide (g i < top)

theorem unicoMax_ok (g : Nat → Nat) (c top i : Nat) (h : unicoMax g c top i = true) :
    g i ≤ top ∧ (g i = top ↔ i = c) := by
  unfold unicoMax at h
  split at h
  · have := eq_of_beq h; omega
  · have := of_decide_eq_true h; omega

set_option maxHeartbeats 5000000
set_option maxRecDepth 6000
theorem picoS (s : Nat) (hs : s ≤ 1020) :
    valorS 255 s ≤ 11184896 ∧ (valorS 255 s = 11184896 ↔ s=510) := by
  have test : todos (unicoMax (valorS 255) 510 11184896) 1021 = true := by decide +kernel
  exact unicoMax_ok _ _ _ _ (caso test s (by omega))

theorem picoQ (q : Nat) (hq : q ≤ 255) :
    valorQ 255 q ≤ 44738051 ∧ (valorQ 255 q = 44738051 ↔ q=127) := by
  have test : todos (unicoMax (valorQ 255) 127 44738051) 256 = true := by decide +kernel
  exact unicoMax_ok _ _ _ _ (caso test q (by omega))

theorem maximos_reales (j : Nat) :
    Minimo (fun xs : List (List Nat) => xs.length = j ∧
      ∀ x ∈ xs, VectorValido 255 4 510 x) (bits (11184896^j)) ∧
    Minimo (fun xs : List (List Nat) => xs.length = j ∧
      ∀ x ∈ xs, Q 255 127 x) (bits (44738051^j)) := by
  have s := catalogoS 510
  have q := catalogoQ 127
  rw [((picoS 510 (by decide)).2.mpr rfl)] at s
  rw [((picoQ 127 (by decide)).2.mpr rfl)] at q
  exact ⟨minimo (repetir s j) (umbral_bits _),minimo (repetir q j) (umbral_bits _)⟩

end Vida
