import SafeBand

/- Construcción de los dos testigos del redondeo común y del nivel entero.
   La entrada ya está orientada para subir desde p hasta la suma inferior l. -/
namespace Vida.SafeRound

variable {m l u k v : Int} {p b a : V}

def grow (m k : Int) (p : V) : V := fun i => min m (p i + k)
def tick (m x : Int) := if x < m then (1 : Int) else 0
def slots (m : Int) (a : V) := total (fun i => tick m (a i))
def remainder (m l k : Int) (p : V) := l - total (grow m k p)

structure Level (m l k : Int) (p : V) : Prop where
  hp : box m p
  hk : 0 ≤ k
  valid : remainder m l k p = 0 ∨
    (0 < remainder m l k p ∧ remainder m l k p < slots m (grow m k p))

theorem growCap (m k : Int) (p : V) : capped m k p (grow m k p) := by
  intro i
  unfold grow
  omega

theorem growBox (hp : box m p) (hk : 0 ≤ k) : box m (grow m k p) := by
  intro i
  have h := hp i
  unfold grow
  omega

theorem nextSum (m k : Int) (p : V) :
    total (grow m (k+1) p) = total (grow m k p) + slots m (grow m k p) := by
  have single (i : I) : grow m (k+1) p i =
      grow m k p i + tick m (grow m k p i) := by
    unfold grow tick
    split <;> omega
  simp only [total,slots,single]
  omega

-- El Nivel puede elegirse para cualquier suma alcanzable por una subida.
theorem hasLevel (hp : box m p) (h1 : total p ≤ l) (h2 : l ≤ 4*m) :
    ∃ k, Level m l k p := by
  have bound (n : Nat) (h : l ≤ total (grow m n p)) : ∃ k, Level m l k p := by
    induction n with
    | zero =>
      have z : grow m 0 p = p := by
        funext i
        have b := hp i
        unfold grow
        omega
      refine ⟨0,hp,by decide, Or.inl ?_⟩
      change l ≤ total (grow m 0 p) at h
      rw [z] at h
      unfold remainder
      rw [z]
      omega
    | succ n ih =>
      by_cases early : l ≤ total (grow m n p)
      · exact ih early
      · change l ≤ total (grow m ((n : Int)+1) p) at h
        by_cases same : l = total (grow m ((n : Int)+1) p)
        · exact ⟨n+1,hp,by omega, Or.inl (by unfold remainder; omega)⟩
        · refine ⟨n,hp,by omega, Or.inr ?_⟩
          have z := nextSum m n p
          unfold remainder
          omega
  have close : grow m m.toNat p = fun _ => m := by
    funext i
    have g := hp i
    unfold grow
    omega
  apply bound m.toNat
  rw [close]
  simp only [total]
  omega

theorem slotMax (m : Int) (a : V) : slots m a ≤ 4 := by
  have cap (i : I) : tick m (a i) ≤ 1 := by unfold tick; split <;> decide
  have h0 := cap 0
  have h1 := cap 1
  have h2 := cap 2
  have h3 := cap 3
  simp only [slots,total]
  omega

private theorem nonempty (h : 2 ≤ slots m a) (j : I) : ∃ i, i ≠ j ∧ a i < m := by
  apply Classical.byContradiction
  intro hn
  have t (i : I) : tick m (a i) ≤ (if i=j then 1 else 0) := by
    unfold tick
    split
    · rename_i ha
      have eq : i=j := by
        apply Classical.byContradiction
        intro ne
        exact hn ⟨i,ne,ha⟩
      simp [eq]
    · split <;> decide
  have r : slots m a ≤ total (bump (fun _ => 0) j 1) := by
    have h0 := t 0
    have h1 := t 1
    have h2 := t 2
    have h3 := t 3
    simp only [slots,bump,total]
    omega
  rw [bumpSum] at r
  have z : total (fun _ => 0) = 0 := by decide
  omega

theorem twoSlots (h : 2 ≤ slots m a) :
    ∃ i j, i ≠ j ∧ a i < m ∧ a j < m := by
  obtain ⟨j,_,hj⟩ := nonempty h 0
  obtain ⟨i,ne,hi⟩ := nonempty h j
  exact ⟨i,j,ne,hi,hj⟩

private theorem fullSlots (m : Int) (a : V) (h : 4 ≤ slots m a) : ∀ i, a i < m := by
  have cap (i : I) : tick m (a i) ≤ 1 := by unfold tick; split <;> decide
  intro i
  apply Classical.byContradiction
  intro hn
  have t : tick m (a i)=0 := by simp [tick,hn]
  have h0 := cap 0
  have h1 := cap 1
  have h2 := cap 2
  have h3 := cap 3
  simp only [slots,total] at h
  have hi : i=0 ∨ i=1 ∨ i=2 ∨ i=3 := (show ∀ x : I, x=0 ∨ x=1 ∨ x=2 ∨ x=3 by decide) i
  rcases hi with v|v|v|v <;> subst i <;> omega

-- Con tres casillas activas hay a lo sumo un tope saturado.
theorem threeSlots (h : 3 ≤ slots m b) : ∃ j, ∀ i, b i=m → i=j := by
  have z (j : I) (hj : b j=m) : tick m (b j)=0 := by simp [tick,hj]
  by_cases sat : ∃ j, b j=m
  · obtain ⟨j,hj⟩ := sat
    refine ⟨j,?_⟩
    intro i hi
    have cor (r : I) : tick m (b r) ≤ 1 := by unfold tick; split <;> decide
    have a0 := cor 0
    have a1 := cor 1
    have a2 := cor 2
    have a3 := cor 3
    have si := z i hi
    have sj := z j hj
    have four : ∀ r : I, r=0 ∨ r=1 ∨ r=2 ∨ r=3 := by decide
    simp only [slots,total] at h
    rcases four i with t|t|t|t <;> subst i <;>
      rcases four j with s|s|s|s <;> subst j <;> first | rfl | omega
  · exact ⟨0,fun i hi => False.elim (sat ⟨i, hi⟩)⟩

-- El desplazamiento que falta puede corregirse en dos subconjuntos disjuntos.
-- Cada testigo está en la cara más próxima del politopo de sumas.
def mobile (m k v : Int) (p b : V) (i : I) : Prop :=
  b i-p i=k ∧ 0 ≤ b i + v ∧ b i + v ≤ m

private theorem onePoint (hb : box m b) (j : I) (ok : mobile m k v p b j)
    (hs : total b + v = l) (hu : l ≤ u) :
    band m l u (bump b j v) ∧ tight m k l p b (bump b j v) := by
  have e := bumpSum b j v
  rw [hs] at e
  refine ⟨⟨?_, by omega, by omega⟩,e,?_⟩
  · intro i
    by_cases hi : i=j
    · subst i
      simpa [bump] using ok.2
    · simpa [bump,hi] using hb i
  · intro i
    by_cases hi : i=j
    · subst i
      exact Or.inl ok.1
    · exact Or.inr (by simp [bump,hi])

theorem pairOne (hc : capped m k p b) (hk : 0 ≤ k) (hb : box m b)
    (hs : total b + v = l) (hu : l ≤ u) (hv : v = 1 ∨ v = -1)
    (z : ∃ i j, i ≠ j ∧ mobile m k v p b i ∧ mobile m k v p b j) :
    best m l u p b (floorCost k l p b) (box m) := by
  obtain ⟨i,j,ne,hi,hj⟩ := z
  have s := onePoint hb i hi hs hu
  have t := onePoint hb j hj hs hu
  apply twins hc hk hb _ _ s.1 t.1 s.2 t.2
  intro a
  by_cases ha : a=i
  · subst a
    simp [bump,ne]
    omega
  · simp only [bump,ite_eq_right ha]
    split <;> omega

def halfA (b : V) (v : Int) : V := fun i => if i=0 ∨ i=1 then b i + v else b i
def halfB (b : V) (v : Int) : V := fun i => if i=0 ∨ i=1 then b i else b i + v

theorem pairTwo (hc : capped m k p b) (hk : 0 ≤ k) (hb : box m b)
    (hs : total b + 2*v = l) (hu : l ≤ u) (hv : v = 1 ∨ v = -1)
    (all : ∀ i, mobile m k v p b i) :
    best m l u p b (floorCost k l p b) (box m) := by
  have u1 : total (halfA b v) = l := by
    simp [halfA,total] at hs ⊢
    omega
  have u2 : total (halfB b v) = l := by
    simp [halfB,total] at hs ⊢
    omega
  have ax : box m (halfA b v) := by
    intro i
    unfold halfA
    split
    · exact (all i).2
    · exact hb i
  have ay : box m (halfB b v) := by
    intro i
    unfold halfB
    split
    · exact hb i
    · exact (all i).2
  refine twins hc hk hb (halfA b v) (halfB b v)
    ⟨ax,by omega,by omega⟩ ⟨ay,by omega,by omega⟩
    ⟨u1, fun i => Or.inl (all i).1⟩ ⟨u2, fun i => Or.inl (all i).1⟩ ?_
  intro i
  unfold halfA halfB
  by_cases h : i=0 ∨ i=1 <;> simp [h] <;> omega

theorem freeLow (plan : Level m l k p) (hu : l ≤ u)
    (low : 2 * remainder m l k p ≤ slots m (grow m k p) ∨ remainder m l k p=0) :
    best m l u p (grow m k p) (floorCost k l p (grow m k p)) (box m) := by
  have hb := growBox plan.hp plan.hk
  have cap := growCap m k p
  have z := plan.valid
  have size := slotMax m (grow m k p)
  have mob (i : I) (h : grow m k p i < m) : mobile m k 1 p (grow m k p) i := by
    have hu0 := hb i
    have hv := cap i
    unfold mobile
    omega
  unfold remainder at low z
  by_cases eq : total (grow m k p) = l
  · have ok : band m l u (grow m k p) := ⟨hb,by omega,by omega⟩
    have t : tight m k l p (grow m k p) (grow m k p) := ⟨eq,fun _ => Or.inr rfl⟩
    apply twins cap plan.hk hb _ _ ok ok t t
    intro i
    omega
  · by_cases e : total (grow m k p) + 1 = l
    · obtain ⟨i,j,ne,ai,aj⟩ := twoSlots
        (show 2 ≤ slots m (grow m k p) by omega)
      exact pairOne cap plan.hk hb e hu (Or.inl rfl) ⟨i,j,ne,mob i ai,mob j aj⟩
    · have a := fullSlots m (grow m k p) (by omega)
      exact pairTwo (v:=1) cap plan.hk hb (by omega) hu (Or.inl rfl) (fun i => mob i (a i))

theorem freeHigh (plan : Level m l k p) (hu : l ≤ u)
    (high : 0 < remainder m l k p ∧ slots m (grow m k p) ≤ 2 * remainder m l k p) :
    best m l u p (grow m (k+1) p) (floorCost (k+1) l p (grow m (k+1) p)) (box m) := by
  have hk := plan.hk
  have hk1 : 0 ≤ k+1 := by omega
  have hb := growBox plan.hp hk1
  have cap := growCap m (k+1) p
  have z := plan.valid
  have size := slotMax m (grow m k p)
  have next := nextSum m k p
  have mob (i : I) (h : grow m k p i < m) : mobile m (k+1) (-1) p (grow m (k+1) p) i := by
    have hp := plan.hp i
    unfold mobile
    unfold grow at h ⊢
    omega
  unfold remainder at high z
  by_cases e : total (grow m (k+1) p) + (-1) = l
  · obtain ⟨i,j,ne,ai,aj⟩ := twoSlots
      (show 2 ≤ slots m (grow m k p) by omega)
    exact pairOne cap hk1 hb e hu (Or.inr rfl) ⟨i,j,ne,mob i ai,mob j aj⟩
  · have a := fullSlots m (grow m k p) (by omega)
    exact pairTwo (v:= -1) cap hk1 hb (by omega) hu (Or.inr rfl) (fun i => mob i (a i))

-- Para la decisión con banda se redondea la magnitud hacia arriba al empatar.
def chosen (m l k : Int) (p : V) : Int :=
  if 0 < remainder m l k p ∧ slots m (grow m k p) ≤ 2 * remainder m l k p
  then k+1 else k

def least (a : V) := min (min (a 0) (a 1)) (min (a 2) (a 3))
def margin (m : Int) (a : V) := min (least a) (least (turn m a))

private theorem leastSpec (a : V) :
    (∀ i, least a ≤ a i) ∧ ∃ i, a i = least a := by
  have four : ∀ r : I, r=0 ∨ r=1 ∨ r=2 ∨ r=3 := by decide
  constructor
  · intro j
    unfold least
    rcases four j with h|h|h|h <;> subst j <;> omega
  · have d : a 0 = least a ∨ a 1 = least a ∨ a 2 = least a ∨ a 3 = least a := by
      unfold least
      omega
    rcases d with t|t|t|t
    · exact ⟨0,t⟩
    · exact ⟨1,t⟩
    · exact ⟨2,t⟩
    · exact ⟨3,t⟩

private theorem makeGap (hc : capped m k p b) (hk : 0 ≤ k) (hb : box m b)
    (many : 3 ≤ slots m b) : Gap m (margin m b) k p b := by
  obtain ⟨bot, ⟨i,ei⟩⟩ := leastSpec b
  obtain ⟨top, ⟨j,ej⟩⟩ := leastSpec (turn m b)
  change m - b j = least (turn m b) at ej
  refine ⟨hc, hk, ?_, ?_, threeSlots many, ?_⟩
  · have i0 := hb i
    have j0 := hb j
    unfold margin
    omega
  · intro z
    have l0 := bot z
    have u0 : least (turn m b) ≤ m-b z := top z
    unfold margin
    omega
  · by_cases d : least b ≤ least (turn m b)
    · exact Or.inl ⟨i,by unfold margin; omega⟩
    · exact Or.inr ⟨j,by unfold margin; omega⟩

private theorem capTotal (ht : box m b) : total b ≤ 4*m := by
  have h0 := ht 0
  have h1 := ht 1
  have h2 := ht 2
  have h3 := ht 3
  unfold total
  omega

theorem commonBest (plan : Level m l k p) (hu : l ≤ u) :
    best m l u p (grow m (chosen m l k p) p)
      (floorCost (chosen m l k p) l p (grow m (chosen m l k p) p)) (box m) := by
  unfold chosen
  split
  · rename_i h
    exact freeHigh plan hu h
  · rename_i h
    have d := plan.valid
    exact freeLow plan hu (by omega)

theorem classify (plan : Level m l k p) (hu : u = min (4*m) (l+2)) :
    let a := grow m (chosen m l k p) p
    band m l u a ∨ (l=total a+1 ∧ u=total a+3 ∧ Gap m (margin m a) (chosen m l k p) p a) := by
  have hl := plan.valid
  have size := slotMax m (grow m k p)
  have hk := plan.hk
  have endlevel := nextSum m k p
  have cap := growBox plan.hp (show 0 ≤ k+1 by omega)
  have maxSum := capTotal cap
  unfold remainder at hl
  by_cases t : 0 < l - total (grow m k p) ∧ slots m (grow m k p) ≤ 2 * (l - total (grow m k p))
  · have eq : chosen m l k p = k + 1 := by
      unfold chosen remainder
      split <;> omega
    dsimp only
    rw [eq]
    left
    exact ⟨cap,by omega,by omega⟩
  · have eq : chosen m l k p = k := by
      unfold chosen remainder
      split <;> omega
    dsimp only
    rw [eq]
    by_cases last : total (grow m k p)=l
    · left
      have limit := capTotal (growBox plan.hp hk)
      exact ⟨growBox plan.hp hk,by omega,by omega⟩
    · right
      exact ⟨by omega,by omega,makeGap (growCap m k p) hk (growBox plan.hp hk) (by omega)⟩

def price (m l u : Int) (b : V) : Int :=
  if l ≤ total b ∧ total b ≤ u then 0 else 1 + 2 * margin m b

theorem bandBest (plan : Level m l k p) (hu : u = min (4*m) (l+2)) (valid : l ≤ u) :
    let a := grow m (chosen m l k p) p
    ∃ q, best m l u p q
      (floorCost (chosen m l k p) l p a + price m l u a) (band m l u) := by
  let a := grow m (chosen m l k p) p
  change ∃ q, best m l u p q
    (floorCost (chosen m l k p) l p a + price m l u a) (band m l u)
  rcases classify plan hu with yes|⟨lo,hi,g⟩
  · have z : price m l u a = 0 := by
      unfold price
      have cond : l ≤ total a ∧ total a ≤ u := yes.2
      simp [cond]
    rw [z,Int.add_zero]
    exact ⟨a,restrict (commonBest plan valid) yes⟩
  · have cost : price m l u a = 1 + 2*margin m a := by
      have n : ¬ (l ≤ total a ∧ total a ≤ u) := by
        change l = total a + 1 at lo
        omega
      simp [price,n]
    rw [cost, ← Int.add_assoc]
    -- La igualdad lo involucra a l en el cálculo del nivel. Reescribimos
    -- solo los extremos de la banda en un lema con el nivel ya fijado.
    have convert (z : Int) (a : V)
        (gap : Gap m (margin m a) z p a) (h1 : l=total a+1) (h2 : u=total a+3) :
        ∃ q, best m l u p q (floorCost z l p a + 1 + 2*margin m a) (band m l u) := by
      rw [h1,h2]
      exact optimum gap
    exact convert _ _ g lo hi

-- Teorema conjunto, para una entrada orientada. Incluye la existencia del
-- nivel, ambos óptimos y el criterio de existencia de reparación sin daño.
theorem rule (hp : box m p) (low : total p ≤ l)
    (hu : u = min (4*m) (l+2)) (valid : l ≤ u) :
    ∃ k, Level m l k p ∧
      (let b := grow m (chosen m l k p) p
       let w := floorCost (chosen m l k p) l p b
       best m l u p b w (box m) ∧ w ≤ 0 ∧
       (∃ q, best m l u p q (w + price m l u b) (band m l u)) ∧
       ((∃ q, band m l u q ∧ ∀ x, band m l u x → change p q x ≤ 0) ↔
         w + price m l u b ≤ 0)) := by
  obtain ⟨j,hj⟩ := hasLevel hp low (by omega)
  have hb := commonBest hj valid
  obtain ⟨a,ha⟩ := bandBest hj hu valid
  refine ⟨j,hj,hb,?_,⟨a,ha⟩,safe_iff ha⟩
  obtain ⟨x,_,hx⟩ := hb.2.2 p hp
  simpa [change] using hx

def flat (n : Int) : V := fun _ => n

-- Dos casos que se pueden probar también en el lector interactivo.
theorem case18 :
    ¬ ∃ q, band 255 17 19 q ∧ ∀ x, band 255 17 19 x → change (flat 4) q x ≤ 0 := by
  have g : Gap 255 4 0 (flat 4) (flat 4) := by
    refine ⟨fun i => Or.inl rfl, by decide, by decide, fun i => ?_, ⟨0,?_⟩, Or.inl ⟨0,rfl⟩⟩
    · unfold flat
      decide
    · intro i h
      unfold flat at h
      omega
  intro test
  have contradiction := (possible g).mp test
  have z : ¬ floorCost 0 (total (flat 4)+1) (flat 4) (flat 4) + 1 + 2*4 ≤ 0 := by decide
  exact z contradiction

theorem case14 :
    best 5 13 15 (flat 2) (triple (flat 3) 3) (-1) (band 5 13 15) := by
  have g : Gap 5 2 1 (flat 2) (flat 3) := by
    refine ⟨fun i => Or.inl rfl, by decide, by decide, fun i => ?_, ⟨0,?_⟩, Or.inr ⟨0,rfl⟩⟩
    · unfold flat
      decide
    · intro i h
      unfold flat at h
      omega
  exact tripleBest g 3 rfl

-- Enunciado sin orientación. Los extremos de lectura −1 y 4m+1 se incluyen.
def both (m l u : Int) (p : V) : Prop :=
  ∃ b w, best m l u p b w (box m) ∧ w ≤ 0 ∧
    (∃ q, best m l u p q (w + price m l u b) (band m l u)) ∧
    ((∃ q, band m l u q ∧ ∀ x, band m l u x → change p q x ≤ 0) ↔
      w + price m l u b ≤ 0)

private theorem upSolution (hp : box m p) (low : total p ≤ l)
    (hu : u = min (4*m) (l+2)) (valid : l ≤ u) : both m l u p := by
  obtain ⟨j, _, claim⟩ := rule hp low hu valid
  exact ⟨_,_,claim⟩

private theorem reversed (m : Int) (a : V) : turn m (turn m a) = a := by
  funext i
  unfold turn
  omega

private theorem sameBox (m : Int) : (fun x => box m (turn m x)) = box m := by
  funext x
  apply propext
  constructor <;> intro h i <;> have z := h i <;> unfold turn at * <;> omega

private theorem sameBand (m l u : Int) :
    (fun x => band m l u (turn m x)) = band m (4*m-u) (4*m-l) := by
  funext x
  apply propext
  have eq := turn_band m (4*m-u) (4*m-l) x
  rw [show 4*m - (4*m-l)=l by omega, show 4*m - (4*m-u)=u by omega] at eq
  exact eq

theorem samePrice (m l u : Int) (a : V) :
    price m (4*m-u) (4*m-l) (turn m a) = price m l u a := by
  have eq : margin m (turn m a) = margin m a := by
    unfold margin
    rw [reversed]
    omega
  have atSum : total (turn m a) = 4*m-total a := by
    simp only [turn,total]
    omega
  unfold price
  rw [eq, atSum]
  split <;> split <;> omega

theorem reverseSolution (result : both m l u p) :
    both m (4*m-u) (4*m-l) (turn m p) := by
  obtain ⟨a,w,h,neg,⟨r,hr⟩,_⟩ := result
  have hi := flip m l u w p a (box m) h
  have ht := flip m l u _ p r (band m l u) hr
  rw [sameBox] at hi
  rw [sameBand, ← samePrice m l u a] at ht
  exact ⟨turn m a,w,hi,neg,⟨turn m r,ht⟩,safe_iff ht⟩

theorem allReadings (m y : Int) (p : V)
    (hp : box m p) (hy : -1 ≤ y ∧ y ≤ 4*m+1) :
    both m (max 0 (y-1)) (min (4*m) (y+1)) p := by
  have hm : 0 ≤ m := by have h := hp 0; omega
  have bottom : 0 ≤ total p := by
    have h0 := hp 0
    have h1 := hp 1
    have h2 := hp 2
    have h3 := hp 3
    unfold total
    omega
  have top := capTotal hp
  let l := max 0 (y-1)
  let u := min (4*m) (y+1)
  have valid : l ≤ u := by unfold l u; omega
  change both m l u p
  by_cases a : total p < l
  · exact upSolution hp (by omega) (by simp only [l,u] at *; omega) valid
  by_cases b : u < total p
  · have hb : box m (turn m p) := by
      intro i
      have h := hp i
      unfold turn
      omega
    have e : total (turn m p) = 4*m-total p := by
      simp only [turn,total]
      omega
    have hu : 4*m-l = min (4*m) (4*m-u+2) := by simp only [l,u] at *; omega
    have rev := upSolution hb (l:=4*m-u) (by omega) hu (by omega)
    have res := reverseSolution rev
    rw [reversed,show 4*m - (4*m-l)=l by omega, show 4*m - (4*m-u)=u by omega] at res
    exact res
  · have good : band m l u p := ⟨hp,by omega,by omega⟩
    have prev := already good
    have cost : price m l u p = 0 := by
      unfold price
      have cond := good.2
      split <;> omega
    refine ⟨p,0,prev.2,by decide,?_⟩
    rw [cost,Int.add_zero]
    exact ⟨⟨p,prev.1⟩,safe_iff prev.1⟩

end Vida.SafeRound

#print axioms Vida.SafeRound.growCap
#print axioms Vida.SafeRound.growBox
#print axioms Vida.SafeRound.nextSum
#print axioms Vida.SafeRound.hasLevel
#print axioms Vida.SafeRound.slotMax
#print axioms Vida.SafeRound.twoSlots
#print axioms Vida.SafeRound.threeSlots
#print axioms Vida.SafeRound.pairOne
#print axioms Vida.SafeRound.pairTwo
#print axioms Vida.SafeRound.freeLow
#print axioms Vida.SafeRound.freeHigh
#print axioms Vida.SafeRound.commonBest
#print axioms Vida.SafeRound.classify
#print axioms Vida.SafeRound.bandBest
#print axioms Vida.SafeRound.rule
#print axioms Vida.SafeRound.case18
#print axioms Vida.SafeRound.case14
#print axioms Vida.SafeRound.samePrice
#print axioms Vida.SafeRound.reverseSolution
#print axioms Vida.SafeRound.allReadings
