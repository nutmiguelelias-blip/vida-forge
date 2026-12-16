import Init

/- R37 y R38. Aritmética exacta en cuatro coordenadas enteras.
   El certificado de nivel se refiere a la propuesta orientada hacia arriba.
   La reflexión de la escala permite usar el mismo certificado en las bajadas.
   El programa NumPy y su ejecución en las fotos se comprueban por separado. -/

namespace Vida.SafeRound

abbrev V := Fin 4 → Int
abbrev I := Fin 4

def total (x : V) := x 0 + x 1 + x 2 + x 3
def loss (p x : V) := total (fun i => (p i - x i)^2)
def change (p q x : V) := loss q x - loss p x
def box (m : Int) (x : V) := ∀ i, 0 ≤ x i ∧ x i ≤ m
def band (m l u : Int) (x : V) := box m x ∧ l ≤ total x ∧ total x ≤ u
def turn (m : Int) (x : V) : V := fun i => m - x i

-- Se exige una cota superior y un testigo en su contra para cada competidor.
def best (m l u : Int) (p b : V) (w : Int) (allowed : V → Prop) : Prop :=
  allowed b ∧ (∀ x, band m l u x → change p b x ≤ w) ∧
  ∀ q, allowed q → ∃ x, band m l u x ∧ w ≤ change p q x

theorem turn_loss (m : Int) (p x : V) : loss (turn m p) (turn m x) = loss p x := by
  unfold loss
  have h : (fun i => (turn m p i - turn m x i)^2) = (fun i => (p i - x i)^2) := by
    funext i
    unfold turn
    grind
  rw [h]

theorem turn_band (m l u : Int) (p : V) :
    band m (4*m-u) (4*m-l) (turn m p) ↔ band m l u p := by
  have a : box m (turn m p) ↔ box m p := by
    constructor <;> intro h i <;> have v := h i <;> unfold turn at * <;> omega
  unfold band
  rw [a]
  simp only [total, turn]
  constructor <;> rintro ⟨c,d,e⟩ <;> exact ⟨c, by omega, by omega⟩

theorem flip (m l u w : Int) (p b : V) (allowed : V → Prop)
    (h : best m l u p b w allowed) :
    best m (4*m-u) (4*m-l) (turn m p) (turn m b) w (fun t => allowed (turn m t)) := by
  have back (x : V) : turn m (turn m x) = x := by
    funext i
    unfold turn
    omega
  refine ⟨by simpa only [back] using h.1, ?_, ?_⟩
  · intro x hx
    have a : band m l u (turn m x) := by
      apply (turn_band m l u (turn m x)).mp
      rwa [back]
    have d := h.2.1 _ a
    have e : change (turn m p) (turn m b) (turn m (turn m x)) = change p b (turn m x) := by
      simp only [change, turn_loss]
    rw [back] at e
    rwa [e]
  · intro q hq
    obtain ⟨x,hx,d⟩ := h.2.2 (turn m q) hq
    refine ⟨turn m x, (turn_band m l u x).mpr hx, ?_⟩
    have e := turn_loss m (turn m q) x
    rw [back] at e
    simpa only [change, e, turn_loss] using d

-- Mover por un único nivel k, deteniéndose al llegar al máximo m.
def capped (m k : Int) (p b : V) : Prop :=
  ∀ i, b i - p i = k ∨ (b i = m ∧ b i - p i ≤ k)

def floorCost (k l : Int) (p b : V) := 2*k*(total b - l) - loss p b

private theorem scalar (p b x : Int) :
    (b-x)^2 - (p-x)^2 = 2*(b-p)*(b-x) - (p-b)^2 := by grind

private theorem capUpper {m k p b x : Int}
    (hc : b-p=k ∨ (b=m ∧ b-p ≤ k)) (hx : x ≤ m) :
    (b-x)^2 - (p-x)^2 ≤ 2*k*(b-x) - (p-b)^2 := by
  rw [scalar]
  rcases hc with a|⟨a,c⟩
  · rw [a]
    exact Int.le_refl _
  · have d := Int.mul_le_mul_of_nonneg_right (show 2*(b-p) ≤ 2*k by omega)
      (show 0 ≤ b-x by omega)
    omega

variable {m k l u : Int} {p b q x : V}

private theorem collect (p b x : V) (k : Int) :
    total (fun i => 2*k*(b i-x i) - (p i-b i)^2) =
    2*k*(total b-total x) - loss p b := by
  simp only [loss,total]
  grind

theorem upper (cap : capped m k p b) (hk : 0 ≤ k) (hx : band m l u x) :
    change p b x ≤ floorCost k l p b := by
  have lower := hx.2.1
  have d := Int.mul_le_mul_of_nonneg_left
    (show total b-total x ≤ total b-l by omega) (show 0 ≤ 2*k by omega)
  have part (i : I) := capUpper (cap i) (hx.1 i).2
  have a := part 0
  have c := part 1
  have e := part 2
  have f := part 3
  have g := collect p b x k
  unfold change floorCost
  simp only [loss,total] at d g ⊢
  omega

def tight (_m k l : Int) (p b x : V) : Prop :=
  total x = l ∧ ∀ i, b i-p i=k ∨ b i=x i

theorem hits (h : tight m k l p b x) :
    change p b x = floorCost k l p b := by
  have eq : (fun i => (b i-x i)^2-(p i-x i)^2) =
      (fun i => 2*k*(b i-x i)-(p i-b i)^2) := by
    funext i
    rw [scalar]
    rcases h.2 i with a|a
    · rw [a]
    · rw [a]
      simp
  have v := congrArg total eq
  rw [collect,h.1] at v
  simp only [change,floorCost,loss,total] at v ⊢
  omega

theorem integerGap (z : Int) : z ≤ z^2 ∧ -z ≤ z^2 := by
  by_cases h : 0 ≤ z
  · by_cases h0 : z=0
    · subst z
      decide
    have p : 0 ≤ z*(z-1) := Int.mul_nonneg h (by omega)
    have eq : z*(z-1) = z^2-z := by grind
    omega
  · have p : 0 ≤ (-z)*(-z-1) := Int.mul_nonneg (by omega) (by omega)
    have eq : (-z)*(-z-1) = z^2+z := by grind
    omega

-- Si el centro entero redondea la media de dos testigos, ninguna alternativa
-- disminuye simultáneamente ambas pérdidas.
private theorem nearMean (b q x y : Int) (lo : -1 ≤ 2*b-x-y) (hi : 2*b-x-y ≤ 1) :
    (b-x)^2 + (b-y)^2 ≤ (q-x)^2 + (q-y)^2 := by
  have z := integerGap (q-b)
  have e : (q-x)^2+(q-y)^2-((b-x)^2+(b-y)^2) =
      2*((q-b)^2 + (q-b)*(2*b-x-y)) := by grind
  have a : 2*b-x-y = -1 ∨ 2*b-x-y = 0 ∨ 2*b-x-y = 1 := by omega
  rcases a with t|t|t <;> rw [t] at e <;> simp at e <;> omega

theorem twins (hc : capped m k p b) (hk : 0 ≤ k) (hb : box m b)
    (v w : V) (av : band m l u v) (aw : band m l u w)
    (tv : tight m k l p b v) (tw : tight m k l p b w)
    (middle : ∀ i, -1 ≤ 2*b i-v i-w i ∧ 2*b i-v i-w i ≤ 1) :
    best m l u p b (floorCost k l p b) (box m) := by
  refine ⟨hb, fun _ hx => upper hc hk hx, ?_⟩
  intro r _
  have h (i : I) := nearMean (b i) (r i) (v i) (w i) (middle i).1 (middle i).2
  have z : loss b v + loss b w ≤ loss r v + loss r w := by
    have a := h 0
    have c := h 1
    have d := h 2
    have e := h 3
    simp only [loss,total]
    omega
  have ea := hits tv
  have eb := hits tw
  by_cases t : floorCost k l p b ≤ change p r v
  · exact ⟨v,av,t⟩
  · refine ⟨w,aw,?_⟩
    unfold change at ea eb t ⊢
    omega

-- Cuando la propuesta ya concuerda, ella misma es una de las verdades posibles.
theorem already (a : band m l u p) :
    best m l u p p 0 (band m l u) ∧ best m l u p p 0 (box m) := by
  have exact0 (x : V) : change p p x = 0 := by simp [change]
  have protect (r : V) : 0 ≤ change p r p := by
    have sq (i : I) : 0 ≤ (r i - p i)^2 := by
      have h := integerGap (r i - p i)
      omega
    have z := sq 0
    have s := sq 1
    have t := sq 2
    have w := sq 3
    simp [change, loss, total]
    omega
  exact ⟨⟨a, fun x _ => Int.le_of_eq (exact0 x), fun r _ => ⟨p,a,protect r⟩⟩,
    ⟨a.1, fun x _ => Int.le_of_eq (exact0 x), fun r _ => ⟨p,a,protect r⟩⟩⟩

-- Si el ganador libre respeta la suma, ya es óptimo con esa restricción.
theorem restrict {w : Int} (a : best m l u p b w (box m)) (h : band m l u b) :
    best m l u p b w (band m l u) :=
  ⟨h, a.2.1, fun q hq => a.2.2 q hq.1⟩

theorem safe_iff {w : Int} (h : best m l u p b w (band m l u)) :
    (∃ q, band m l u q ∧ ∀ x, band m l u x → change p q x ≤ 0) ↔ w ≤ 0 := by
  constructor
  · rintro ⟨q,hq,hx⟩
    obtain ⟨x,h1,h2⟩ := h.2.2 q hq
    exact Int.le_trans h2 (hx x h1)
  · intro hw
    exact ⟨b,h.1,fun x hx => Int.le_trans (h.2.1 x hx) hw⟩

end Vida.SafeRound

#print axioms Vida.SafeRound.turn_loss
#print axioms Vida.SafeRound.turn_band
#print axioms Vida.SafeRound.flip
#print axioms Vida.SafeRound.upper
#print axioms Vida.SafeRound.hits
#print axioms Vida.SafeRound.integerGap
#print axioms Vida.SafeRound.twins
#print axioms Vida.SafeRound.already
#print axioms Vida.SafeRound.restrict
#print axioms Vida.SafeRound.safe_iff
