import Init

/- G29. Certificado para un bloque de cuatro intensidades de un canal.
   Aritmética entera exacta. Se comprueban las condiciones de optimalidad
   como hipótesis, no la implementación de ordenación ni su aritmética finita. -/
namespace CertifiedChange

abbrev Block := Fin 4 → Int

def total (x : Block) := x 0 + x 1 + x 2 + x 3

def compatible (M L U : Int) (x : Block) : Prop :=
  (∀ i, 0 ≤ x i ∧ x i ≤ M) ∧ L ≤ total x ∧ total x ≤ U

def loss (p x : Block) := total fun i => (p i - x i) ^ 2

def damage (p q x : Block) := loss q x - loss p x

-- El término cuadrático en el original se cancela.
theorem affine (p q x : Int) :
    (q - x)^2 - (p - x)^2 = q^2 - p^2 + 2 * (p-q) * x := by
  grind

structure Cut (M L U t : Int) (p q z : Block) : Prop where
  valid : compatible M L U z
  full : ∀ i, t < p i - q i → z i = M
  empty : ∀ i, p i - q i < t → z i = 0
  upper : 0 < t → total z = U
  lower : t < 0 → total z = L

variable {M L U t : Int} {p q x z : Block}

private theorem signBound {a b : Int} (hp : 0 < a → b ≤ 0)
    (hn : a < 0 → 0 ≤ b) : a * b ≤ 0 := by
  by_cases h : 0 ≤ a
  · by_cases e : a = 0
    · simp [e]
    have k := Int.mul_le_mul_of_nonneg_left (hp (by omega)) h
    simpa using k
  · have k := Int.mul_le_mul_of_nonneg_right (show a ≤ 0 by omega) (hn (by omega))
    simpa using k

-- Restar t a cada peso deja un producto de signo conocido en cada posición.
private theorem localBound (c : Cut M L U t p q z) (hx : compatible M L U x)
    (i : Fin 4) :
    (q i - x i)^2 - (p i - x i)^2 ≤
    (q i - z i)^2 - (p i - z i)^2 + 2*t*(x i-z i) := by
  have h := hx.1 i
  have k : (p i - q i - t) * (x i - z i) ≤ 0 := by
    apply signBound
    · intro a
      rw [c.full i (by omega)]
      omega
    · intro a
      rw [c.empty i (by omega)]
      omega
  rw [affine, affine]
  grind

theorem maximum (c : Cut M L U t p q z) (hx : compatible M L U x) :
    damage p q x ≤ damage p q z := by
  have h := hx.2
  have k : t * (total x - total z) ≤ 0 := by
    apply signBound
    · intro a
      rw [c.upper a]
      omega
    · intro a
      rw [c.lower a]
      omega
  have a := localBound c hx 0
  have b := localBound c hx 1
  have d := localBound c hx 2
  have e := localBound c hx 3
  unfold damage loss
  unfold total at k ⊢
  simp only [Int.mul_sub, Int.mul_add, Int.mul_assoc] at k a b d e ⊢
  omega

theorem safe (c : Cut M L U t p q z) (accept : damage p q z ≤ 0)
    (hx : compatible M L U x) : loss q x ≤ loss p x := by
  have h := maximum c hx
  unfold damage at h accept
  omega

-- Si la propuesta inicial es posible, ella misma es un original de prueba.
private theorem squareBound (a : Int) : 0 ≤ a^2 ∧ (a^2 ≤ 0 → a = 0) := by
  by_cases h : a = 0
  · simp [h]
  have k : 0 < a^2 := by
    by_cases pos : 0 < a
    · exact Int.pow_pos pos
    · have k := Int.mul_pos (show 0 < -a by omega) (show 0 < -a by omega)
      have eq : a^2 = -a * -a := by grind
      rwa [eq]
  omega

theorem unchanged (c : Cut M L U t p q z) (accept : damage p q z ≤ 0)
    (hp : compatible M L U p) : q = p := by
  have h := safe c accept hp
  simp [loss, total] at h
  have a := squareBound (q 0 - p 0)
  have b := squareBound (q 1 - p 1)
  have d := squareBound (q 2 - p 2)
  have e := squareBound (q 3 - p 3)
  funext i
  have cases : i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 := by omega
  rcases cases with rfl | rfl | rfl | rfl <;> omega

-- Ejemplo del documento. Redondear hasta entrar en la banda duplica el error.
theorem rounding :
    let p : Block := fun _ => 4
    let q : Block := fun i => if i = 0 then 5 else 4
    let x : Block := fun i => if i = 1 then 5 else 4
    ¬ compatible 255 17 19 p ∧ compatible 255 17 19 q ∧
      compatible 255 17 19 x ∧ loss p x = 1 ∧ loss q x = 2 := by
  unfold compatible
  decide

#print axioms unchanged
#print axioms rounding
#print axioms affine
#print axioms maximum
#print axioms safe
end CertifiedChange
