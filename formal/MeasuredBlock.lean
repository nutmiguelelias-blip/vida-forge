import Std

/-! Medición de un bloque de cuatro enteros y coste de los índices de tamaño fijo.
    El archivo no presupone ninguna propiedad de un sensor real ni de un generador. -/

namespace MeasuredBlock

def lower (m s r t : Int) := max (max 0 (r - m)) (max (t - m) (r + t - s))

def upper (m s r t : Int) := min (min m r) (min t (m + r + t - s))

def valid (m a b c d : Int) :=
  0 ≤ a ∧ a ≤ m ∧ 0 ≤ b ∧ b ≤ m ∧ 0 ≤ c ∧ c ≤ m ∧ 0 ≤ d ∧ d ≤ m

def restore (s r t a : Int) := (a, r - a, t - a, s - r - t + a)

def measure (a b c d : Int) := (a+b+c+d, a+b, a+c)

theorem interval (m s r t a : Int) :
    valid m a (r-a) (t-a) (s-r-t+a) ↔
    lower m s r t ≤ a ∧ a ≤ upper m s r t := by
  unfold valid lower upper
  omega

theorem compatible (s r t a : Int) :
    measure a (r-a) (t-a) (s-r-t+a) = (s, r, t) := by
  simp only [measure, Prod.mk.injEq]
  omega

theorem exactC (m a b c d : Int) (ok : valid m a b c d) :
    let s := a+b+c+d
    let r := a+b
    let t := a+c
    let l := lower m s r t
    let i := a-l
    0 ≤ i ∧ i < upper m s r t - l + 1 ∧
      restore s r t (l+i) = (a,b,c,d) := by
  dsimp only
  have bounds := interval m (a+b+c+d) (a+b) (a+c) a
  unfold valid at ok bounds
  simp only [restore, Prod.mk.injEq]
  omega

theorem exactD (a b c d : Int) :
    let s := a+b+c+d
    let r := a+b
    let t := a+c
    let u := a+d
    restore s r t ((r+t+u-s)/2) = (a,b,c,d) := by
  dsimp only
  simp only [restore, Prod.mk.injEq]
  omega

theorem impossibleWithoutIndex :
    ¬ ∃ f : (Int × Int × Int) → Int × Int × Int × Int,
      ∀ a b c d, valid 1 a b c d → f (measure a b c d) = (a,b,c,d) := by
  rintro ⟨f, h⟩
  have u := h 0 1 1 0 (by unfold valid; decide)
  have v := h 1 0 0 1 (by unfold valid; decide)
  change f (2,1,1) = _ at u v
  rw [u] at v
  contradiction

/- Cada paso de la codificación con bases distintas tiene inversa. -/
theorem radixStep {z n i cap : Nat} (hz : z < cap) (hi : i < n) :
    i + n*z < cap*n ∧ (i+n*z)/n = z ∧ (i+n*z)%n = i := by
  have hn : 0 < n := by omega
  have h := Nat.mul_le_mul_left n hz
  rw [Nat.mul_succ, Nat.mul_comm n cap] at h
  rw [Nat.add_mul_div_left _ _ hn, Nat.div_eq_of_lt hi, Nat.zero_add,
      Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hi]
  omega

theorem radixInverse {n z cap : Nat} (hn : 0 < n) (hz : z < cap*n) :
    z/n < cap ∧ z%n < n ∧ z%n+n*(z/n) = z :=
  ⟨(Nat.div_lt_iff_lt_mul hn).mpr hz, Nat.mod_lt z hn, Nat.mod_add_div z n⟩

/- Principio del palomar para los primeros n y m naturales. -/
theorem capacity (n m : Nat) (f : Nat → Nat)
    (bounded : ∀ i, i < n → f i < m)
    (inj : ∀ i j, i < n → j < n → f i = f j → i = j) : n ≤ m := by
  induction n generalizing m f with
  | zero => exact Nat.zero_le _
  | succ n ih =>
    cases m with
    | zero => have := bounded n (by omega); omega
    | succ m =>
      let g := fun i => if f i = m then f n else f i
      have distinct : ∀ i, i < n → f i ≠ f n := by
        intro i hi eq
        have := inj i n (by omega) (by omega) eq
        omega
      apply Nat.succ_le_succ
      apply ih m g
      · intro i hi
        have := distinct i hi
        have := bounded i (by omega)
        have := bounded n (by omega)
        dsimp only [g]
        split <;> omega
      · intro i j hi hj eq
        have a := distinct i hi
        have b := distinct j hj
        apply inj i j (by omega) (by omega)
        dsimp only [g] at eq
        split at eq <;> split at eq <;> omega

/-- Cualquier código de longitud fija con inversa sobre las 6^64 opciones. -/
theorem need166 (k : Nat) (enc dec : Nat → Nat)
    (bound : ∀ i, i < 6^64 → enc i < 2^k)
    (roundtrip : ∀ i, i < 6^64 → dec (enc i) = i) : 166 ≤ k := by
  have h : 6^64 ≤ 2^k := by
    apply capacity _ _ enc bound
    intro i j hi hj eq
    exact (roundtrip i hi).symm.trans ((congrArg dec eq).trans (roundtrip j hj))
  apply Nat.le_of_not_lt
  intro bad
  have h' := Nat.pow_le_pow_right (n:=2) (by decide) (show k ≤ 165 by omega)
  have impossible : (2:Nat)^165 < 6^64 := by decide
  omega

theorem enough166 : ∃ enc dec : Nat → Nat,
    (∀ i, i < 6^64 → enc i < 2^166) ∧
    (∀ i, i < 6^64 → dec (enc i) = i) := by
  exact ⟨id, id, fun _ h => Nat.lt_of_lt_of_le h (by decide), fun _ _ => rfl⟩

/- Conexión con los píxeles. Los seis bloques binarios de suma 2 se numeran.
   El orden de esta demostración coloca el primer dígito en el extremo menor.
   Invertir la lista da la convención del programa Python. -/
abbrev Block := Nat × Nat × Nat × Nat

def binary (x : Block) : Prop :=
  x.1 < 2 ∧ x.2.1 < 2 ∧ x.2.2.1 < 2 ∧ x.2.2.2 < 2 ∧
  x.1 + x.2.1 + x.2.2.1 + x.2.2.2 = 2

def block : Nat → Block
  | 0 => (0,0,1,1)
  | 1 => (0,1,0,1)
  | 2 => (0,1,1,0)
  | 3 => (1,0,0,1)
  | 4 => (1,0,1,0)
  | _ => (1,1,0,0)

def digit (x : Block) : Nat :=
  if x.1 = 0 then
    if x.2.1 = 0 then 0 else if x.2.2.1 = 0 then 1 else 2
  else
    if x.2.1 = 1 then 5 else if x.2.2.1 = 0 then 3 else 4

theorem block_digit (x : Block) (hx : binary x) :
    digit x < 6 ∧ block (digit x) = x := by
  obtain ⟨a,b,c,d⟩ := x
  simp only [binary] at hx
  simp only [digit]
  split
  · split
    · simp only [block, Prod.mk.injEq]; omega
    · split <;> simp only [block, Prod.mk.injEq] <;> omega
  · split
    · simp only [block, Prod.mk.injEq]; omega
    · split <;> simp only [block, Prod.mk.injEq] <;> omega

theorem digit_block (i : Nat) (h : i < 6) :
    binary (block i) ∧ digit (block i) = i := by
  have cases : i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 ∨ i = 4 ∨ i = 5 := by omega
  rcases cases with h|h|h|h|h|h <;> subst i <;> unfold binary <;> decide

def code : List Block → Nat
  | [] => 0
  | x :: xs => digit x + 6 * code xs

def expand : Nat → Nat → List Block
  | 0, _ => []
  | n+1, z => block (z%6) :: expand n (z/6)

theorem code_ok (xs : List Block) (ok : ∀ x ∈ xs, binary x) :
    code xs < 6^xs.length ∧ expand xs.length (code xs) = xs := by
  induction xs with
  | nil => exact ⟨by decide, rfl⟩
  | cons x xs ih =>
    have a := block_digit x (ok x (by simp))
    have b := ih (fun y hy => ok y (by simp [hy]))
    obtain ⟨hm, hd, ht⟩ := radixStep b.1 a.1
    simp only [code, List.length_cons, Nat.pow_succ, expand, hd, ht, a.2, b.2]
    exact ⟨hm, True.intro⟩

theorem expand_ok (n z : Nat) (h : z < 6^n) :
    (expand n z).length = n ∧ (∀ x ∈ expand n z, binary x) ∧ code (expand n z) = z := by
  induction n generalizing z with
  | zero =>
    have : z = 0 := by simpa using h
    subst z
    simp [expand, code]
  | succ n ih =>
    rw [Nat.pow_succ] at h
    obtain ⟨hd, ht, hi⟩ := radixInverse (by decide : 0 < 6) h
    have a := digit_block _ ht
    have b := ih _ hd
    refine ⟨by simp [expand, b.1], ?_, ?_⟩
    · intro x hx
      rw [expand, List.mem_cons] at hx
      rcases hx with rfl|hx
      · exact a.1
      · exact b.2.1 x hx
    · rw [expand, code, a.2, b.2.2, hi]

theorem exactMinimum :
    (∃ enc : List Block → Nat, ∃ dec : Nat → List Block, ∀ xs : List Block,
      xs.length = 64 → (∀ x ∈ xs, binary x) →
      enc xs < 2^166 ∧ dec (enc xs) = xs) ∧
    (∀ k : Nat, ∀ enc : List Block → Nat, ∀ dec : Nat → List Block,
      (∀ xs : List Block, xs.length = 64 → (∀ x ∈ xs, binary x) →
       enc xs < 2^k ∧ dec (enc xs) = xs) → 166 ≤ k) := by
  constructor
  · refine ⟨code, expand 64, ?_⟩
    intro xs hlen hx
    have h := code_ok xs hx
    rw [hlen] at h
    exact ⟨Nat.lt_of_lt_of_le h.1 (by decide), h.2⟩
  · intro k enc dec ok
    apply need166 k (fun z => enc (expand 64 z)) (fun w => code (dec w))
    · intro z hz
      have h := expand_ok 64 z hz
      exact (ok _ h.1 h.2.1).1
    · intro z hz
      have h := expand_ok 64 z hz
      exact (congrArg code (ok _ h.1 h.2.1).2).trans h.2.2

#print axioms block_digit
#print axioms digit_block
#print axioms code_ok
#print axioms expand_ok
#print axioms exactMinimum

#print axioms interval
#print axioms compatible
#print axioms exactC
#print axioms exactD
#print axioms impossibleWithoutIndex
#print axioms radixStep
#print axioms radixInverse
#print axioms capacity
#print axioms need166
#print axioms enough166

end MeasuredBlock
