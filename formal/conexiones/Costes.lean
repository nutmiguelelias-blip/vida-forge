import Sumas

namespace Vida

def bits (n : Nat) := if n ≤ 1 then 0 else (n-1).log2 + 1

theorem umbral_bits (n : Nat) : Umbral n (bits n) := by
  unfold Umbral bits
  split
  · simp; omega
  · have h := Nat.log2_self_le (show n-1 ≠ 0 by omega)
    have p : n-1 < 2 ^ ((n-1).log2 + 1) := Nat.lt_log2_self
    rw [Nat.add_sub_cancel]
    omega

theorem menor_bits {n k : Nat} (h : n ≤ 2^k) : bits n ≤ k := by
  have x := umbral_bits n
  apply Nat.le_of_not_lt
  intro t
  have y := Nat.pow_le_pow_right (by decide : 0 < 2) (show k ≤ bits n-1 by omega)
  unfold Umbral at x
  omega

theorem exacto_bits {n k : Nat} (h : Umbral n k) : bits n = k := by
  have x := umbral_bits n
  have y := menor_bits h.1
  rcases h.2 with h|h
  · omega
  by_cases z : bits n < k
  · have w := Nat.pow_le_pow_right (by decide : 0 < 2) (show bits n ≤ k-1 by omega)
    have := x.1
    omega
  omega

theorem minimo_lote {X I : Type} [Inhabited X] (F : I → X → Prop)
    (c : I → Nat) (h : ∀ i, Cuenta (F i) (c i)) (is : List I) :
    Minimo (lote F is) (bits (is.map c).prod) :=
  minimo (lote_exacto F c h is) (umbral_bits _)

theorem beneficio (ns : List Nat) : bits ns.prod ≤ (ns.map bits).sum := by
  induction ns with
  | nil => decide
  | cons n ns ih =>
    simp only [List.prod_cons,List.map_cons,List.sum_cons]
    apply menor_bits
    rw [Nat.pow_add]
    exact Nat.mul_le_mul (umbral_bits n).1
      (Nat.le_trans (umbral_bits ns.prod).1 (Nat.pow_le_pow_right (by decide) ih))

def coste (fijo opciones n : Nat) := fijo*n + bits (opciones^n)
def costeS := coste 10 11184896
def costeQ := coste 8 44738051

theorem cuenta_num {n k : Nat} (h : n ≤ 2^k ∧ 2^(k-1) < n) : bits n = k :=
  exacto_bits ⟨h.1,Or.inr h.2⟩

theorem control64 :
    bits (6^64)=166 ∧ 64 * bits 6 = 192 ∧ 192-166=26 ∧ (166+7)/8=21 ∧
    bits (15^64)=251 ∧ 64 * bits 15=256 ∧
    bits (11184896^64)=1499 ∧ bits (44738051^64)=1627 ∧
    costeS 64=2139 ∧ costeQ 64=2139 ∧ 2139-64*32=91 ∧
    bits (65536^64)=1024 ∧ bits (256^64)=512 ∧ bits (1^64)=0 := by
  have h1 := cuenta_num (n:=6^64) (k:=166) (by decide +kernel)
  have h2 := cuenta_num (n:=15^64) (k:=251) (by decide +kernel)
  have h3 := cuenta_num (n:=11184896^64) (k:=1499) (by decide +kernel)
  have h4 := cuenta_num (n:=44738051^64) (k:=1627) (by decide +kernel)
  have h5 := cuenta_num (n:=65536^64) (k:=1024) (by decide +kernel)
  have h6 := cuenta_num (n:=256^64) (k:=512) (by decide +kernel)
  unfold costeS costeQ coste
  rw [h1,h2,h3,h4,h5,h6]
  decide

theorem ganancia_de_cuantizar (n : Nat) : costeQ n ≤ costeS n := by
  unfold costeQ costeS coste
  have e : 44738051^n ≤ 2^(2*n + bits (11184896^n)) := by
    rw [Nat.pow_add,Nat.pow_mul]
    apply Nat.le_trans _ (Nat.mul_le_mul_left _ (umbral_bits (11184896^n)).1)
    rw [← Nat.mul_pow]
    exact Nat.pow_le_pow_left (by decide) n
  have := menor_bits e
  omega

def todos (p : Nat → Bool) : Nat → Bool
  | 0 => true
  | k+1 => p k && todos p k

theorem caso {p : Nat → Bool} {n : Nat} (h : todos p n = true) (j : Nat) (hj : j < n) :
    p j = true := by
  induction n with
  | zero => omega
  | succ n ih =>
    rw [todos,Bool.and_eq_true] at h
    by_cases he : j = n
    · exact he ▸ h.1
    exact ih h.2 (by omega)

-- Certificado aritmético. El cociente solo propone una cota, que se comprueba
-- en ambos sentidos sobre números enteros, sin aproximar ningún logaritmo.
def prueba (n : Nat) :=
  let a := (33415*n+999)/1000
  decide (11184896^n ≤ 2^(a-10*n) ∧ (a-10*n=0 ∨ 2^(a-10*n-1) < 11184896^n) ∧
          44738051^n ≤ 2^(a-8*n) ∧ (a-8*n=0 ∨ 2^(a-8*n-1) < 44738051^n))

set_option maxHeartbeats 1500000 in
set_option maxRecDepth 2048 in
theorem primer_desempate :
    (∀ n : Nat, n < 200 → costeS n = costeQ n) ∧
    costeS 200 = 6684 ∧ costeQ 200 = 6683 := by
  have h : todos prueba 200 = true := by decide +kernel
  unfold costeS costeQ coste
  constructor
  · intro n hn
    have v := caso h n hn
    unfold prueba at v
    dsimp only at v
    have e := of_decide_eq_true v
    rw [exacto_bits ⟨e.1,e.2.1⟩, exacto_bits e.2.2]
    omega
  · have hs := cuenta_num (n:=11184896^200) (k:=4684) (by decide +kernel)
    have hq := cuenta_num (n:=44738051^200) (k:=5083) (by decide +kernel)
    rw [hs,hq]
    decide

end Vida
