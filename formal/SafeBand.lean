import SafeRound

/- R38. Si falta una unidad en la suma, se puede alcanzar cualquiera de los
   extremos de la banda. Se prueba tanto el coste suficiente como el necesario. -/

namespace Vida.SafeRound

variable {p b x q : V} {m d k : Int}

def bump (a : V) (j : I) (r : Int) : V := fun i => a i + if i=j then r else 0
def triple (a : V) (j : I) : V := bump (fun i => a i+1) j (-1)
def norm (a : V) := total (fun i => (a i)^2)

private theorem addTotal (a b : V) :
    total (fun i => a i + b i) = total a + total b := by
  simp only [total]
  omega

private theorem monoTotal {a b : V} (h : ∀ i, a i ≤ b i) : total a ≤ total b := by
  have f := h 0
  have g := h 1
  have u := h 2
  have v := h 3
  simp only [total]
  omega

theorem bumpSum (a : V) (j : I) (r : Int) :
    total (bump a j r) = total a + r := by
  unfold bump
  rw [addTotal]
  have h : j=0 ∨ j=1 ∨ j=2 ∨ j=3 := (show ∀ i : I, i=0 ∨ i=1 ∨ i=2 ∨ i=3 by decide) j
  rcases h with e|e|e|e <;> subst j <;> simp [total]

theorem tripleSum (a : V) (j : I) : total (triple a j) = total a + 3 := by
  unfold triple
  rw [bumpSum]
  simp only [total]
  omega

private theorem deltaTruth (p b x : V) (j : I) (r : Int) :
    change p b (bump x j r) = change p b x + 2*r*(p j - b j) := by
  have h : j=0 ∨ j=1 ∨ j=2 ∨ j=3 := (show ∀ i : I, i=0 ∨ i=1 ∨ i=2 ∨ i=3 by decide) j
  rcases h with e|e|e|e <;> subst j <;> simp [change,loss,total,bump] <;> grind

theorem bumpChange (p b x : V) (j : I) :
    change p (bump b j 1) x = change p b x + 1 + 2*(b j-x j) := by
  have h : j=0 ∨ j=1 ∨ j=2 ∨ j=3 := (show ∀ i : I, i=0 ∨ i=1 ∨ i=2 ∨ i=3 by decide) j
  rcases h with e|e|e|e <;> subst j <;> simp [change,loss,total,bump] <;> grind

theorem tripleChange (p b x : V) (j : I) :
    change p (triple b j) x =
      change p b x + 3 + 2*(total b - total x + x j - b j) := by
  have h : j=0 ∨ j=1 ∨ j=2 ∨ j=3 := (show ∀ i : I, i=0 ∨ i=1 ∨ i=2 ∨ i=3 by decide) j
  rcases h with e|e|e|e <;> subst j <;> simp [change,loss,total,bump,triple] <;> grind

-- Una coordenada no positiva y otra estrictamente positiva en toda
-- perturbación entera cuya suma está entre 1 y 3.
private theorem signs (e : V) (a : 1 ≤ total e) (b : total e ≤ 3) :
    (∃ i, e i ≤ 0) ∧ ∃ i, 1 ≤ e i := by
  unfold total at a b
  constructor
  · apply Classical.byContradiction
    intro h
    have g (i : I) : 1 ≤ e i := by
      have k : ¬ e i ≤ 0 := fun hi => h ⟨i,hi⟩
      omega
    have g0 := g 0
    have g1 := g 1
    have g2 := g 2
    have g3 := g 3
    omega
  · apply Classical.byContradiction
    intro h
    have g (i : I) : e i ≤ 0 := by
      have k : ¬ 1 ≤ e i := fun hi => h ⟨i,hi⟩
      omega
    have g0 := g 0
    have g1 := g 1
    have g2 := g 2
    have g3 := g 3
    omega

-- Al excluir una coordenada, entre las tres restantes existe una cuya
-- doble variación queda por debajo de la energía de las cuatro.
theorem spare (e : V) (ban : I) (h : 1 ≤ total e) :
    ∃ i, i ≠ ban ∧ 2*e i + 1 ≤ norm e := by
  have big : 1 ≤ norm e := Int.le_trans h (monoTotal fun i => (integerGap (e i)).1)
  apply Classical.byContradiction
  intro bad
  let a : V := bump (fun _ => norm e) ban (-norm e)
  have bound (i : I) : a i ≤ 2*(e i)^2 := by
    have g := integerGap (e i)
    by_cases v : i=ban
    · subst i
      simp [a,bump]
      omega
    · have r : ¬ 2*e i + 1 ≤ norm e := fun hi => bad ⟨i,v,hi⟩
      simp [a,bump,v]
      omega
  have s := monoTotal bound
  have t : total a = 3 * norm e := by
    unfold a
    rw [bumpSum]
    simp only [total]
    omega
  have j : total (fun i => 2*(e i)^2) = 2 * norm e := by
    simp only [norm,total]
    omega
  rw [t,j] at s
  omega

structure Gap (m d k : Int) (p b : V) : Prop where
  cap : capped m k p b
  hk : 0 ≤ k
  hd : 0 ≤ d
  room : ∀ i, d ≤ b i ∧ b i + d ≤ m
  slots : ∃ j, ∀ i, b i = m → i=j
  edge : (∃ i, b i=d) ∨ (∃ i, b i+d=m)

def move (b : V) (j t z : I) (d : Int) :=
  bump (bump (bump b j d) t (-d)) z 1

private theorem makeSpare (h : Gap m d k p b) (e : V) (he : 1 ≤ total e) (j : I) :
    ∃ z, 2*e z + 1 ≤ norm e ∧ b z < m ∧ (z ≠ j ∨ d = 0) := by
  have hd := h.hd
  by_cases hv : d=0
  · obtain ⟨ban,hban⟩ := h.slots
    obtain ⟨z,hz,a⟩ := spare e ban he
    have v := h.room z
    have r : b z ≠ m := fun ht => hz (hban z ht)
    exact ⟨z,a,by omega, Or.inr hv⟩
  · obtain ⟨z,hz,a⟩ := spare e j he
    have v := h.room z
    exact ⟨z,a,by omega, Or.inl hz⟩

private theorem moveValid (h : Gap m d k p b) (j t z : I)
    (full : b z < m) (hj : z ≠ j ∨ d = 0) :
    band m (total b + 1) (total b + 3) (move b j t z d) ∧
    tight m k (total b + 1) p b (move b j t z d) := by
  have hh : total (move b j t z d) = total b + 1 := by
    simp only [move,bumpSum]
    omega
  have hd := h.hd
  have valid : box m (move b j t z d) := by
    intro i
    have room := h.room i
    by_cases a : i=z
    · subst i
      simp only [move,bump, ite_true]
      by_cases r : z=j
      · have hd0 : d=0 := hj.resolve_left (fun v => v r)
        simp [hd0]
        omega
      · simp only [ite_eq_right r]
        split <;> omega
    · simp only [move,bump,ite_eq_right a]
      split <;> split <;> omega
  refine ⟨⟨valid, by omega, by omega⟩, hh, ?_⟩
  intro i
  rcases h.cap i with e|⟨e,_⟩
  · exact Or.inl e
  · have room := h.room i
    have hd0 : d=0 := by omega
    have a : i ≠ z := by intro eq; subst i; omega
    right
    simp [move,bump,hd0,a]

theorem necessary (h : Gap m d k p b)
    (ok : band m (total b + 1) (total b + 3) q) :
    ∃ x, band m (total b + 1) (total b + 3) x ∧
      floorCost k (total b + 1) p b + 1 + 2*d ≤ change p q x := by
  let e : V := fun i => q i - b i
  have sums : 1 ≤ total e ∧ total e ≤ 3 := by
    have v := ok.2
    simp only [e,total] at v ⊢
    omega
  obtain ⟨⟨j,hj⟩, ⟨t,ht⟩⟩ := signs e sums.1 sums.2
  obtain ⟨z,small,full,dist⟩ := makeSpare h e sums.1 j
  have valid := moveValid h j t z full dist
  refine ⟨_, valid.1, ?_⟩
  have exact0 := hits valid.2
  have a : change b q b = norm e := by
    simp [change,loss,norm,e,total]
  have eq : change b q (move b j t z d) =
      norm e + 2*d*(e t-e j) - 2*e z := by
    simp only [move,deltaTruth,a]
    unfold e
    grind
  have bound := Int.mul_le_mul_of_nonneg_left
    (show 1 ≤ e t-e j by omega) (show 0 ≤ 2*d by have := h.hd; omega)
  have sum : change p q (move b j t z d) =
    change p b (move b j t z d) + change b q (move b j t z d) := by
      unfold change
      omega
  rw [sum, exact0, eq]
  omega

-- Dos extremos de la banda. Se necesita que al menos una entrada sea d
-- o quede a distancia d del techo.
theorem singleBest (h : Gap m d k p b) (i : I) (hi : b i=d) :
    best m (total b + 1) (total b + 3) p (bump b i 1)
      (floorCost k (total b + 1) p b + 1 + 2*d) (band m (total b+1) (total b+3)) := by
  have hd := h.hd
  have free : b i < m := by
    obtain ⟨j,hj⟩ := h.slots
    have hm : 0 < m := by
      have a := h.room 0
      have c := h.room 1
      by_cases v : m=0
      · have e : (0 : I) = 1 := (hj 0 (by omega)).trans (hj 1 (by omega)).symm
        exact False.elim (by revert e; decide)
      · omega
    have r := h.room i
    omega
  refine ⟨⟨?_, ?_, ?_⟩, ?_, fun _ hq => necessary h hq⟩
  · intro j
    have s := h.room j
    by_cases hj : j=i
    · subst j
      simp [bump]
      omega
    · simp [bump,hj]
      omega
  · rw [bumpSum]
    omega
  · rw [bumpSum]
    omega
  · intro t ht
    rw [bumpChange]
    have z := (ht.1 i).1
    have a := upper h.cap h.hk ht
    omega

theorem tripleBest (h : Gap m d k p b) (i : I) (hi : b i+d=m) :
    best m (total b + 1) (total b + 3) p (triple b i)
      (floorCost k (total b + 1) p b + 1 + 2*d) (band m (total b+1) (total b+3)) := by
  have hd := h.hd
  refine ⟨⟨?_, ?_, ?_⟩, ?_, fun _ hq => necessary h hq⟩
  · intro j
    have s := h.room j
    by_cases hj : j=i
    · subst j
      simp [triple,bump]
      omega
    · have ne : b j ≠ m := by
        intro a
        obtain ⟨u,hu⟩ := h.slots
        exact hj ((hu j a).trans (hu i (by omega)).symm)
      simp [triple,bump,hj]
      omega
  · rw [tripleSum]
    omega
  · rw [tripleSum]
    omega
  · intro t ht
    rw [tripleChange]
    have z := (ht.1 i).2
    have a := upper h.cap h.hk ht
    have f := ht.2.1
    omega

theorem optimum (h : Gap m d k p b) :
    ∃ q, best m (total b + 1) (total b + 3) p q
      (floorCost k (total b + 1) p b + 1 + 2*d) (band m (total b+1) (total b+3)) := by
  rcases h.edge with ⟨i,hi⟩|⟨i,hi⟩
  · exact ⟨_,singleBest h i hi⟩
  · exact ⟨_,tripleBest h i hi⟩

theorem possible (h : Gap m d k p b) :
    (∃ q, band m (total b + 1) (total b + 3) q ∧
      ∀ x, band m (total b + 1) (total b + 3) x → change p q x ≤ 0) ↔
      floorCost k (total b + 1) p b + 1 + 2*d ≤ 0 := by
  obtain ⟨q,hq⟩ := optimum h
  exact safe_iff hq

end Vida.SafeRound

#print axioms Vida.SafeRound.bumpSum
#print axioms Vida.SafeRound.tripleSum
#print axioms Vida.SafeRound.bumpChange
#print axioms Vida.SafeRound.tripleChange
#print axioms Vida.SafeRound.spare
#print axioms Vida.SafeRound.necessary
#print axioms Vida.SafeRound.singleBest
#print axioms Vida.SafeRound.tripleBest
#print axioms Vida.SafeRound.optimum
#print axioms Vida.SafeRound.possible
